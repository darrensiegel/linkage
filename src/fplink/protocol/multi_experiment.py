"""Backend-neutral orchestration over a single immutable prepared experiment."""

from pathlib import Path
from uuid import uuid4

from fplink.artifacts import bundle, read_json
from fplink.datasets.preparation import verify_source_snapshot
from fplink.errors import ConfigError, ResourceError
from fplink.protocol.calibration import CalibrationOptions, calibrate_run
from fplink.protocol.enrollment import (
    ExtractionOverrides,
    extract_run,
    load_run,
    prepare_run,
)
from fplink.protocol.evaluation import evaluate_run, validate_analysis
from fplink.protocol.linkage import LinkRuntime, link_package
from fplink.protocol.stages import load_stage, seal_stage
from fplink.reporting import report_run
from fplink.resource_io import atomic_json, fingerprint, redact


def run_multi(config, options):
    from fplink.experiment import scientific_config
    from fplink.protocol.comparison import compare_analyses

    if (
        config.calibration.method == "fixed"
        and len(config.backends) > 1
        and set(config.calibration.backend_fixed_thresholds) != set(config.backends)
    ):
        raise ConfigError(
            "Both-backend fixed mode requires backend_fixed_thresholds for both backends"
        )
    if config.runtime.resume:
        if options.run_dir is None:
            raise ConfigError("run --resume requires --run-dir")
        run = options.run_dir.absolute()
        load_run(run)
        verify_source_snapshot(run, config, workflow_readback=True)
        matches = []
        for directory in (run / "workflows").glob("*"):
            receipt = load_stage(directory, "workflow")
            if receipt.inputs == {"config": fingerprint(scientific_config(config))}:
                matches.append(directory)
        if len(matches) != 1:
            raise ConfigError(
                "Select a run with exactly one compatible completed workflow"
            )
        result = read_json(matches[0] / "summary.json")
        if options.analysis_dir is not None:
            selected = [
                Path(s["calibration"]["analysis_dir"])
                for s in result["backends"].values()
                if "calibration" in s
            ]
            if len(selected) != 1 or options.analysis_dir.absolute() != selected[0]:
                raise ConfigError(
                    "--analysis-dir must select the single-backend workflow analysis; omit it for all"
                )
        for name, stages in result["backends"].items():
            if "calibration" in stages:
                analysis = Path(stages["calibration"]["analysis_dir"])
                validate_analysis(run, analysis)
                if (
                    load_stage(analysis / "calibration", "calibration").identity
                    != result["receipts"][name]["calibration"]
                ):
                    raise ResourceError("Workflow calibration binding changed")
            for stage, field in [
                ("link", "output_dir"),
                ("evaluation", "evaluation_dir"),
                ("report", "report_dir"),
            ]:
                if stage in stages:
                    output = Path(stages[stage][field])
                    manifest = load_stage(
                        output,
                        stage,
                        "result.json" if stage == "link" else "manifest.json",
                    )
                    if manifest.identity != result["receipts"][name][stage]:
                        raise ResourceError("Workflow stage binding changed")
        if result.get("comparison"):
            receipt = load_stage(
                Path(result["comparison"]["comparison_dir"]), "comparison"
            )
            if receipt.identity != result["comparison_receipt"]:
                raise ResourceError("Workflow comparison binding changed")
        return {**result, "action": "reused"}
    if options.run_dir or options.analysis_dir:
        raise ConfigError(
            "run selectors require --resume; use staged commands to add a backend"
        )
    prepared = prepare_run(config)
    run = Path(prepared["run_dir"])
    results = {}
    errors = {}
    receipts = {}
    for name in config.backends:
        stages = {}
        try:
            stages["enrollment"] = extract_run(
                run,
                ExtractionOverrides(
                    offline=config.runtime.offline,
                    workers=config.runtime.workers,
                    device=config.runtime.device,
                    inference_batch_size=config.runtime.inference_batch_size,
                    score_block_size=config.runtime.score_block_size,
                    worker_timeout_seconds=config.runtime.worker_timeout_seconds,
                ),
                backend=name,
            )
            stages["calibration"] = calibrate_run(
                run,
                CalibrationOptions(
                    offline=config.runtime.offline,
                    workers=config.runtime.workers,
                    device=config.runtime.device,
                    score_block_size=config.runtime.score_block_size,
                ),
                backend=name,
            )
            analysis = Path(stages["calibration"]["analysis_dir"])
            attack = stages["calibration"]["attack_dir"]
            if attack:
                from fplink.protocol.stages import load_enrollment

                _, _, _, record, _ = load_enrollment(run, backend=name)
                runtime = LinkRuntime(
                    workers=config.runtime.workers,
                    score_block_size=config.runtime.score_block_size,
                )
                if name == "nbis":
                    runtime.nbis_bin_dir = Path(record["paths"]["bin"])
                stages["link"] = link_package(
                    Path(attack), analysis / "links" / uuid4().hex, runtime
                )
                stages["evaluation"] = evaluate_run(
                    run, Path(stages["link"]["output_dir"]), analysis
                )
                stages["report"] = report_run(
                    run,
                    analysis,
                    evaluation_dir=Path(stages["evaluation"]["evaluation_dir"]),
                )
            else:
                stages["report"] = report_run(run, analysis)
        except (ResourceError, ConfigError, OSError, ValueError) as exc:
            errors[name] = redact(str(exc))
        results[name] = stages
        receipts[name] = {}
        for stage, field in [
            ("calibration", "analysis_dir"),
            ("link", "output_dir"),
            ("evaluation", "evaluation_dir"),
            ("report", "report_dir"),
        ]:
            if stage in stages:
                path = Path(stages[stage][field])
                if stage == "calibration":
                    path = path / "calibration"
                receipts[name][stage] = load_stage(
                    path, stage, "result.json" if stage == "link" else "manifest.json"
                ).identity
    comparison = None
    if set(results) == {"nbis", "deepprint"} and all(
        "evaluation" in r for r in results.values()
    ):
        comparison = compare_analyses(
            run,
            Path(results["nbis"]["calibration"]["analysis_dir"]),
            Path(results["deepprint"]["calibration"]["analysis_dir"]),
            run / "comparisons" / uuid4().hex,
        )
    complete = not errors and all(
        "evaluation" in r and all(s.get("successful", False) for s in r.values())
        for r in results.values()
    )
    if len(config.backends) > 1:
        complete = complete and comparison is not None and comparison["successful"]
    summary = {
        "schema_version": 2,
        "run_dir": str(run),
        "backends": results,
        "receipts": receipts,
        "errors": errors,
        "comparison": comparison,
        "status": "complete" if complete else "incomplete",
        "successful": bool(complete),
        "action": "ran",
    }
    if comparison:
        summary["comparison_receipt"] = load_stage(
            Path(comparison["comparison_dir"]), "comparison"
        ).identity
    output = run / "workflows" / uuid4().hex
    with bundle(output, run) as stage:
        atomic_json(stage / "summary.json", summary)
        seal_stage(
            stage, "workflow", {"config": fingerprint(scientific_config(config))}
        )
    return {**summary, "workflow_dir": str(output)}
