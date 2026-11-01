"""Phase 4 AC-020..024: direct staged experiment orchestration/readback."""

from __future__ import annotations

from pathlib import Path
from uuid import uuid4

from fplink.artifacts import bundle, read_json
from fplink.config import AppConfig, Model
from fplink.datasets.preparation import validate_phase
from fplink.errors import ConfigError, ResourceError
from fplink.protocol.attack import load_attack
from fplink.protocol.calibration import CalibrationOptions, calibrate_run
from fplink.protocol.enrollment import ExtractionOverrides, extract_run, prepare_run
from fplink.protocol.evaluation import evaluate_run, validate_analysis
from fplink.protocol.linkage import (
    LinkRuntime,
    link_package,
    load_link,
    resolve_backend,
)
from fplink.protocol.stages import load_enrollment, load_stage, seal_stage
from fplink.reporting import report_run
from fplink.resource_io import atomic_json, fingerprint, redact


class RunOptions(Model):
    run_dir: Path | None = None
    analysis_dir: Path | None = None


def scientific_config(config: AppConfig) -> dict:
    value = config.model_dump(mode="json", exclude={"runtime"})
    # Optional new input controls must not change old workflow config identities.
    if value["dataset"].get("errata") is None:
        value["dataset"].pop("errata", None)
    if value["dataset"].get("inventory_scope") == "root":
        value["dataset"].pop("inventory_scope", None)
    if not value["calibration"].get("backend_fixed_thresholds"):
        value["calibration"].pop("backend_fixed_thresholds", None)
    if value.get("deepprint") is None:
        value.pop("deepprint", None)
    return value


def run_experiment(config: AppConfig, options: RunOptions | None = None) -> dict:
    options = options or RunOptions()
    validate_phase(config)
    if config.backends != ["nbis"]:
        from fplink.protocol.multi_experiment import run_multi

        return run_multi(config, options)
    if config.runtime.resume:
        if options.run_dir is None:
            raise ConfigError("run --resume requires --run-dir")
        run = options.run_dir.absolute()
        workflow = read_json(run / "workflow.json")
        expected = workflow.get("identity")
        if expected != fingerprint(
            {k: v for k, v in workflow.items() if k != "identity"}
        ):
            raise ResourceError("Workflow identity mismatch")
        if workflow["config_identity"] != fingerprint(scientific_config(config)):
            raise ResourceError("Workflow readback settings changed; use a new run")
        load_enrollment(run)
        from fplink.datasets.preparation import verify_source_snapshot

        verify_source_snapshot(run, config, workflow_readback=True)
        stages = workflow["stages"]
        if "calibration" not in stages:
            raise ResourceError(
                "Workflow stopped before calibration; inspect private diagnostics"
            )
        analysis = Path(stages["calibration"]["analysis_dir"])
        if options.analysis_dir and options.analysis_dir.absolute() != analysis:
            raise ResourceError("Selected analysis does not match completed workflow")
        _, _, enrolled, _, decision = validate_analysis(run, analysis)
        _, _, _, record, _ = load_enrollment(run)
        backend = resolve_backend(
            LinkRuntime(nbis_bin_dir=Path(record["paths"]["bin"]))
        )
        if backend.fingerprint()["identity"] != enrolled.backend_fingerprint:
            raise ResourceError("Workflow runtime fingerprint changed")
        receipts = workflow["receipts"]
        if (
            load_stage(analysis / "calibration", "calibration").identity
            != receipts["calibration"]
        ):
            raise ResourceError("Workflow calibration identity mismatch")
        if "link" in stages:
            attack, _ = load_attack(analysis / "attack/nbis")
            linked, summary, _, _ = load_link(Path(stages["link"]["output_dir"]))
            if (
                linked.identity != receipts["link"]
                or summary.package_id != attack.package_id
                or summary.policy != decision.policy
            ):
                raise ResourceError("Workflow linkage binding mismatch")
        if "evaluation" in stages:
            evaluation = load_stage(
                Path(stages["evaluation"]["evaluation_dir"]), "evaluation"
            )
            if (
                "link" not in stages
                or evaluation.identity != receipts["evaluation"]
                or evaluation.inputs["link_result"] != linked.identity
            ):
                raise ResourceError("Workflow evaluation binding mismatch")
        if "report" in stages:
            report = load_stage(Path(stages["report"]["report_dir"]), "report")
            if (
                report.identity != receipts["report"]
                or report.inputs["decision"] != decision.identity
            ):
                raise ResourceError("Workflow report binding mismatch")
            if (
                "evaluation" in stages
                and report.inputs.get("evaluation") != evaluation.identity
            ):
                raise ResourceError("Workflow report/evaluation binding mismatch")
        return {**workflow, "action": "reused"}
    if options.run_dir is not None or options.analysis_dir is not None:
        raise ConfigError(
            "--run-dir/--analysis-dir on run require --resume; new work uses a new run"
        )
    prepared = prepare_run(config)
    run = Path(prepared["run_dir"])
    stages = {"prepare": prepared}
    errors = []
    try:
        stages["enrollment"] = extract_run(
            run,
            ExtractionOverrides(
                offline=config.runtime.offline,
                workers=config.runtime.workers,
                device=config.runtime.device,
            ),
        )
        stages["calibration"] = calibrate_run(
            run,
            CalibrationOptions(
                offline=config.runtime.offline,
                workers=config.runtime.workers,
                device=config.runtime.device,
            ),
        )
        analysis = Path(stages["calibration"]["analysis_dir"])
        attack = stages["calibration"]["attack_dir"]
        if attack is not None:
            _, _, _, record, _ = load_enrollment(run)
            stages["link"] = link_package(
                Path(attack),
                analysis / "links" / uuid4().hex,
                LinkRuntime(
                    nbis_bin_dir=Path(record["paths"]["bin"]),
                    workers=config.runtime.workers,
                    offline=config.runtime.offline,
                ),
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
    except (ResourceError, OSError, ValueError) as exc:
        errors.append(redact(str(exc)))
    complete = (
        not errors
        and all(stage.get("successful", False) for stage in stages.values())
        and "evaluation" in stages
    )
    status = (
        "complete"
        if complete
        else "blocked"
        if "evaluation" not in stages
        else "incomplete"
    )
    result = {
        "schema_version": 1,
        "run_dir": str(run),
        "config_identity": fingerprint(scientific_config(config)),
        "status": status,
        "successful": complete,
        "stages": stages,
        "errors": errors,
        "action": "ran",
    }
    if errors:
        with bundle(run / "private/workflow-failures" / uuid4().hex, run) as stage:
            atomic_json(stage / "errors.json", {"errors": errors})
            (stage / "report.md").write_text(
                "# Blocked experiment\n\nA stage could not finish. Inspect private diagnostics; no missing results are presented as successful.\n"
            )
            seal_stage(
                stage,
                "workflow-failure",
                {"config_identity": result["config_identity"]},
            )
    receipts = {}
    if "calibration" in stages:
        receipts["calibration"] = load_stage(
            Path(stages["calibration"]["analysis_dir"]) / "calibration", "calibration"
        ).identity
    for key, field in (
        ("link", "output_dir"),
        ("evaluation", "evaluation_dir"),
        ("report", "report_dir"),
    ):
        if key in stages:
            receipts[key] = load_stage(
                Path(stages[key][field]),
                key,
                "result.json" if key == "link" else "manifest.json",
            ).identity
    result["receipts"] = receipts
    result["identity"] = fingerprint(result)
    atomic_json(run / "workflow.json", result)
    return result
