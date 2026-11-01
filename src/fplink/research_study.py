"""Receipt-bound research calibration before any held-out template extraction."""

from pathlib import Path
from uuid import uuid4

from fplink.artifacts import bundle, checked_path, read_json
from fplink.backends.registry import enrollment_backend
from fplink.config import resolve_config
from fplink.datasets.preparation import verify_source_snapshot
from fplink.errors import ResourceError
from fplink.protocol.calibration import (
    CalibrationInput,
    CalibrationOptions,
    WeightedCalibrationInput,
    calibrate_run,
    fit_threshold,
    load_decision,
)
from fplink.protocol.enrollment import extract_run, load_run
from fplink.protocol.evaluation import evaluate_run
from fplink.protocol.export import export_records, load_export
from fplink.protocol.linkage import LinkRuntime, link_package
from fplink.protocol.search import load_scores
from fplink.protocol.stages import load_stage, seal_stage, truth_projection
from fplink.reporting import report_run
from fplink.resource_io import atomic_json, digest, fingerprint


def check_population(protocol, declaration, recipe, selection):
    expected = selection["selected_recipe"]
    if recipe != expected or selection.get("final_data_used") is not False:
        raise ResourceError("Selected recipe must be frozen using development only")
    groups = {
        split: {s.capture.subject_group_id for s in protocol.slots if s.split == split}
        for split in ["calibration", "test"]
    }
    development = set(declaration["development_people"])
    if groups["calibration"] != set(declaration["calibration_people"]) or groups[
        "test"
    ] != set(declaration["final_people"]):
        raise ResourceError("Prepared population differs from reserved declaration")
    if groups["calibration"] & groups["test"] or development & (
        groups["calibration"] | groups["test"]
    ):
        raise ResourceError("Development/calibration/final people must be disjoint")
    if (
        declaration.get("counts") is not None
        and protocol.counts != declaration["counts"]
    ):
        raise ResourceError("Prepared membership counts differ from study declaration")
    if protocol.counts["calibration"]["a"] != protocol.counts["test"]["a"]:
        raise ResourceError("Calibration and final gallery sizes must agree")


def precalibrate_study(
    run_dir: Path, declaration_path: Path, selection_path: Path, output: Path
):
    run = run_dir.absolute()
    prepared, protocol = load_run(run)
    config = resolve_config(run / "config.resolved.yaml", require_dataset=False)
    if config.deepprint is None:
        raise ResourceError("Study requires explicit preprocessing recipe")
    declaration = read_json(declaration_path)
    study_guard = checked_path(
        declaration_path.absolute().parent,
        ".final-" + digest(declaration_path) + ".started.json",
    )
    if study_guard.exists():
        raise ResourceError("This declared final population has already been opened")
    selection = read_json(selection_path)
    if selection["declaration_sha256"] != digest(declaration_path):
        raise ResourceError("Study declaration binding changed")
    if declaration.get("reserved_manifest_sha256") is not None and (
        config.dataset.manifest is None
        or digest(config.dataset.manifest) != declaration["reserved_manifest_sha256"]
    ):
        raise ResourceError("Reserved capture manifest differs from study declaration")
    check_population(
        protocol, declaration, config.deepprint.model_dump(mode="json"), selection
    )
    if (run / "enrollment.deepprint.json").exists():
        raise ResourceError(
            "Final population already enrolled; choose a genuinely untouched declared run"
        )
    verify_source_snapshot(run, config, metadata_only=True)
    provider, record = enrollment_backend("deepprint", config)
    identity = provider.fingerprint()["identity"]
    slots = [s for s in protocol.slots if s.split == "calibration"]
    source = Path(read_json(run / "private/source.json")["root"])
    output = output.absolute()
    with bundle(output, Path(output.anchor)) as stage:
        private = stage / "private/enrollment"
        private.mkdir(parents=True)
        attempts = provider.extract_slots(
            slots,
            source,
            private,
            config.runtime.work_dir / "cache/enrollment/deepprint",
            identity,
        )
        if provider.fingerprint()["identity"] != identity:
            raise ResourceError("Encoder changed during preliminary calibration")
        templates = {
            s.record_id: p
            for s, (r, p) in zip(slots, attempts, strict=True)
            if r.status == "success" and p is not None
        }
        if len(templates) != len(slots):
            raise ResourceError(
                "Preliminary calibration enrollment incomplete; no final extraction permitted"
            )
        export_records(
            stage / "private/calibration",
            slots,
            templates,
            identity,
            "complete",
            backend="deepprint",
            texture_weight=config.deepprint.texture_weight,
        )
        _, refs = load_export(stage / "private/calibration")
        scored = provider.score_matrix(
            refs["b"],
            refs["a"],
            stage / "private/scores.csv",
            workers=config.runtime.workers,
        )
        matrix = load_scores(stage / "private/scores.csv", scored.model_dump())
        truth = truth_projection(run, "calibration")
        a = {r["finger_id"]: r["record_id"] for r in truth if r["side"] == "a"}
        b = {r["record_id"]: r for r in truth if r["side"] == "b"}
        model = (
            CalibrationInput
            if config.deepprint.texture_weight is None
            else WeightedCalibrationInput
        )
        data = model(
            **(
                {"texture_weight": config.deepprint.texture_weight}
                if config.deepprint.texture_weight is not None
                else {}
            ),
            scores=matrix,
            mates={r.record_id: a.get(b[r.record_id]["finger_id"]) for r in refs["b"]},
            intended_known=sum(r["membership"] == "overlap" for r in b.values()),
            intended_unknown=sum(r["membership"] == "b_only" for r in b.values()),
            backend_fingerprint=identity,
            complete=True,
        )
        decision = fit_threshold(data, config.calibration)
        if decision.policy is None or decision.status != "complete":
            raise ResourceError(
                "Calibration unsupported; final evaluation remains unopened"
            )
        atomic_json(stage / "private/input.json", data.model_dump(mode="json"))
        atomic_json(stage / "decision.json", decision.model_dump(mode="json"))
        atomic_json(stage / "selection.json", selection)
        atomic_json(stage / "declaration.json", declaration)
        seal_stage(
            stage,
            "study-precalibration",
            {
                "run": digest(run / "run.json"),
                "config": digest(run / "config.resolved.yaml"),
                "declaration": digest(declaration_path),
                "study_guard": str(study_guard),
                "selection": digest(selection_path),
                "backend": identity,
                "decision": decision.identity,
            },
        )
    return {
        "preliminary_dir": str(output),
        "successful": True,
        "decision_id": decision.identity,
        "policy": decision.policy.model_dump(),
    }


def complete_study(run_dir: Path, preliminary: Path, output: Path):
    run = run_dir.absolute()
    if output.exists():
        raise ResourceError("Choose a fresh final output before opening the holdout")
    receipt = load_stage(preliminary, "study-precalibration")
    if receipt.inputs["run"] != digest(run / "run.json") or receipt.inputs[
        "config"
    ] != digest(run / "config.resolved.yaml"):
        raise ResourceError("Preliminary decision belongs to another frozen run")
    decision = load_decision(preliminary / "decision.json")
    if (
        fingerprint(decision.model_dump(mode="json", exclude={"identity"}))
        != decision.identity
        or decision.identity != receipt.inputs["decision"]
    ):
        raise ResourceError("Preliminary decision identity changed")
    if decision.status != "complete" or decision.policy is None:
        raise ResourceError(
            "Final evaluation requires a complete sealed calibration policy"
        )
    config = resolve_config(run / "config.resolved.yaml", require_dataset=False)
    _, protocol = load_run(run)
    check_population(
        protocol,
        read_json(preliminary / "declaration.json"),
        config.deepprint.model_dump(mode="json") if config.deepprint else None,
        read_json(preliminary / "selection.json"),
    )
    provider, _ = enrollment_backend("deepprint", config)
    if provider.fingerprint()["identity"] != receipt.inputs["backend"]:
        raise ResourceError("Selected encoder recipe/environment changed")
    marker = checked_path(run, "private/study-final.started.json")
    marker.parent.mkdir(parents=True, exist_ok=True)
    if marker.exists():
        raise FileExistsError("Final run already opened")
    study_guard = Path(receipt.inputs["study_guard"])
    if study_guard.name != ".final-" + receipt.inputs["declaration"] + ".started.json":
        raise ResourceError("Invalid study-level guard binding")
    with study_guard.open("x") as stream:
        import json

        json.dump({"run": str(run), "decision": decision.identity}, stream)
    with marker.open("x") as stream:
        json.dump(
            {"preliminary_receipt": receipt.identity, "decision": decision.identity},
            stream,
        )
    # Only now may the encoder process the test population. Calibration templates
    # are success-only cache hits; both populations retain original frozen identities.
    enrolled = extract_run(run, backend="deepprint")
    if not enrolled["successful"]:
        raise ResourceError(
            "Final enrollment incomplete; retained as failed study, no retry"
        )
    calibrated = calibrate_run(run, CalibrationOptions(), backend="deepprint")
    analysis = Path(calibrated["analysis_dir"])
    replayed = load_decision(analysis / "calibration/decision.json")
    if replayed.identity != decision.identity:
        raise ResourceError(
            "Calibration replay differs from policy sealed before final extraction"
        )
    linked = link_package(
        Path(calibrated["attack_dir"]),
        analysis / "links" / uuid4().hex,
        LinkRuntime(score_block_size=config.runtime.score_block_size),
    )
    evaluated = evaluate_run(run, Path(linked["output_dir"]), analysis)
    reported = report_run(
        run, analysis, evaluation_dir=Path(evaluated["evaluation_dir"])
    )
    result = {
        "run_dir": str(run),
        "calibration": calibrated,
        "link": linked,
        "evaluation": evaluated,
        "report": reported,
        "preliminary_receipt": receipt.identity,
        "decision_replayed_exactly": True,
        "successful": all(
            r["successful"] for r in [calibrated, linked, evaluated, reported]
        ),
    }
    with bundle(output.absolute(), Path(output.absolute().anchor)) as stage:
        atomic_json(stage / "summary.json", result)
        seal_stage(
            stage,
            "study-final",
            {
                "preliminary": receipt.identity,
                "run": digest(run / "run.json"),
                "decision": decision.identity,
            },
        )
    return result
