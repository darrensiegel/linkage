"""Phase 4 AC-001..005: restricted calibration-only gallery search fitting."""

from __future__ import annotations

from decimal import Decimal
from pathlib import Path
from typing import Any, Literal
from uuid import uuid4

import yaml
from pydantic import Field, ValidationError

from fplink.artifacts import bundle, read_json
from fplink.backends.nbis import NbisBackend
from fplink.config import (
    CalibrationConfig,
    Device,
    Model,
    RuntimeConfig,
    UniqueSafeLoader,
    merge,
)
from fplink.errors import ConfigError, ResourceError
from fplink.protocol.export import load_export
from fplink.protocol.search import (
    DecisionPolicy,
    OrderedScores,
    apply_policy,
    load_scores,
    summarize_search,
)
from fplink.protocol.stages import (
    load_enrollment,
    load_stage,
    seal_stage,
    truth_projection,
)
from fplink.resource_io import atomic_json, digest, fingerprint, safe_path


class CalibrationInput(Model):
    scores: OrderedScores
    mates: dict[str, str | None]
    intended_known: int = Field(ge=0)
    intended_unknown: int = Field(ge=0)
    backend_fingerprint: str
    complete: bool = True


class CalibrationDecision(Model):
    schema_version: Literal[1] = 1
    recipe: Literal["gallery-max-v1"] = "gallery-max-v1"
    method: Literal["search_fpir", "fixed"]
    status: Literal["complete", "incomplete", "blocked"]
    policy: DecisionPolicy | None
    target_fpir: float
    backend_fingerprint: str
    input_fingerprint: str
    support: dict
    candidates: list[dict]
    reason: str | None = None
    identity: str


class WeightedCalibrationInput(CalibrationInput):
    texture_weight: float = Field(ge=0, le=1, allow_inf_nan=False)


class WeightedCalibrationDecision(Model):
    schema_version: Literal[2] = 2
    recipe: Literal["gallery-max-weighted-v1"] = "gallery-max-weighted-v1"
    method: Literal["search_fpir", "fixed"]
    status: Literal["complete", "incomplete", "blocked"]
    policy: DecisionPolicy | None
    target_fpir: float
    backend_fingerprint: str
    input_fingerprint: str
    support: dict
    candidates: list[dict]
    reason: str | None = None
    identity: str
    texture_weight: float = Field(ge=0, le=1, allow_inf_nan=False)


def load_decision(path):
    value = read_json(path)
    model = {1: CalibrationDecision, 2: WeightedCalibrationDecision}.get(
        value.get("schema_version")
    )
    if model is None:
        raise ResourceError("Unsupported calibration decision schema")
    return model.model_validate(value)


def fit_threshold(
    data: CalibrationInput, settings: CalibrationConfig
) -> CalibrationDecision | WeightedCalibrationDecision:
    summaries = summarize_search(data.scores)
    if set(data.mates) != set(data.scores.probe_ids):
        raise ResourceError("Calibration labels do not match calibration probes")
    usable_known = [
        p
        for p in summaries
        if p.scoring_status == "success"
        and data.mates[p.b_record_id] in data.scores.gallery_ids
    ]
    usable_unknown = [
        p
        for p in summaries
        if p.scoring_status == "success" and data.mates[p.b_record_id] is None
    ]
    support = {
        "intended_known": data.intended_known,
        "intended_unknown": data.intended_unknown,
        "usable_known": len(usable_known),
        "usable_unknown": len(usable_unknown),
        "unknown_resolution": 1 / len(usable_unknown) if usable_unknown else None,
        "coverage_complete": data.complete
        and all(p.scoring_status == "success" for p in summaries),
        "correct_known_accepted": None,
        "unknown_accepted": None,
        "achieved_fpir": None,
    }
    policy = None
    candidates: list[dict[str, Any]] = []
    reason = None
    status = "complete" if support["coverage_complete"] else "incomplete"
    if settings.method == "fixed":
        policy = DecisionPolicy(kind="threshold", value=settings.fixed_threshold)
        reason = "Explicit fixed-threshold sensitivity; not fitted FPIR support"
    elif (
        any(p.scoring_status != "success" for p in summaries)
        or not usable_known
        or not usable_unknown
    ):
        status = "blocked"
        reason = "Search fitting requires complete score rows, a usable known mate and an unknown probe"
    else:
        thresholds = sorted(
            {p.best_score for p in summaries if p.best_score is not None}
        )
        choices = [DecisionPolicy(kind="threshold", value=v) for v in thresholds] + [
            DecisionPolicy(kind="reject_all")
        ]
        for choice in choices:
            decisions = {p.b_record_id: p for p in apply_policy(summaries, choice)}
            correct = sum(
                decisions[p.b_record_id].accepted
                and decisions[p.b_record_id].predicted_a_record_id
                == data.mates[p.b_record_id]
                for p in usable_known
            )
            unknown = sum(decisions[p.b_record_id].accepted for p in usable_unknown)
            eligible = Decimal(unknown) <= Decimal(str(settings.target_fpir)) * len(
                usable_unknown
            )
            candidates.append(
                {
                    "policy": choice.model_dump(),
                    "correct_known_accepted": correct,
                    "unknown_accepted": unknown,
                    "eligible": eligible,
                }
            )
        valid = [c for c in candidates if c["eligible"]]
        best = min(
            valid,
            key=lambda c: (
                -c["correct_known_accepted"],
                c["unknown_accepted"],
                0 if c["policy"]["kind"] == "reject_all" else 1,
                -(c["policy"]["value"] or 0),
            ),
        )
        policy = DecisionPolicy.model_validate(best["policy"])
    if policy:
        predictions = {p.b_record_id: p for p in apply_policy(summaries, policy)}
        support["correct_known_accepted"] = sum(
            predictions[p.b_record_id].accepted
            and predictions[p.b_record_id].predicted_a_record_id
            == data.mates[p.b_record_id]
            for p in usable_known
        )
        support["unknown_accepted"] = sum(
            predictions[p.b_record_id].accepted for p in usable_unknown
        )
        support["achieved_fpir"] = (
            support["unknown_accepted"] / len(usable_unknown)
            if usable_unknown
            else None
        )
    content = {
        "schema_version": 1,
        "recipe": "gallery-max-v1",
        "method": settings.method,
        "status": status,
        "policy": policy.model_dump() if policy else None,
        "target_fpir": settings.target_fpir,
        "backend_fingerprint": data.backend_fingerprint,
        "input_fingerprint": fingerprint(data.model_dump(mode="json")),
        "support": support,
        "candidates": candidates,
        "reason": reason,
    }
    model = CalibrationDecision
    if isinstance(data, WeightedCalibrationInput):
        content.update(
            schema_version=2,
            recipe="gallery-max-weighted-v1",
            texture_weight=data.texture_weight,
        )
        model = WeightedCalibrationDecision
    return model.model_validate({**content, "identity": fingerprint(content)})


class CalibrationOptions(Model):
    method: Literal["search_fpir", "fixed"] | None = None
    target_fpir: float | None = Field(default=None, ge=0, le=1, allow_inf_nan=False)
    fixed_threshold: float | None = Field(default=None, allow_inf_nan=False)
    workers: int | None = Field(default=None, gt=0)
    offline: bool | None = None
    device: Device | None = None
    nbis_bin_dir: Path | None = None
    config: Path | None = None
    analysis_dir: Path | None = None
    resume: bool = False
    score_block_size: int | None = Field(default=None, gt=0)


def calibration_settings(run: Path, options: CalibrationOptions):
    try:
        return _calibration_settings(run, options)
    except (yaml.YAMLError, TypeError, KeyError, ValidationError) as exc:
        raise ConfigError("Invalid calibration/runtime configuration") from exc


def _calibration_settings(run: Path, options: CalibrationOptions):
    frozen = yaml.load(
        (run / "config.resolved.yaml").read_text(), Loader=UniqueSafeLoader
    )
    settings = frozen["calibration"]
    runtime = frozen["runtime"]
    if options.config:
        supplied = yaml.load(options.config.read_text(), Loader=UniqueSafeLoader)
        if supplied is None:
            supplied = {}
        if not isinstance(supplied, dict):
            raise ConfigError("Calibration config must be a mapping")
        if any(
            not isinstance(supplied.get(key, {}), dict)
            for key in ("calibration", "runtime")
        ):
            raise ConfigError("Calibration/runtime sections must be mappings")
        for key in supplied:
            if key not in {"calibration", "runtime"} and supplied[key] != frozen.get(
                key
            ):
                raise ConfigError(
                    "Cannot change frozen dataset/protocol/enrollment settings"
                )
        if set(supplied.get("runtime", {})) - {
            "workers",
            "offline",
            "device",
            "resume",
            "allow_partial",
        }:
            raise ConfigError("Cannot change frozen workspace/settings")
        settings = merge(settings, supplied.get("calibration", {}))
        runtime = merge(runtime, supplied.get("runtime", {}))
    settings = merge(
        settings,
        options.model_dump(
            include={"method", "target_fpir", "fixed_threshold"}, exclude_none=True
        ),
    )
    runtime = merge(
        runtime,
        options.model_dump(include={"workers", "offline", "device"}, exclude_none=True),
    )
    runtime = RuntimeConfig.model_validate(runtime).model_dump(mode="json")
    if frozen["protocol"]["mode"] not in {"smoke", "main"} or runtime["device"] not in {
        "cpu",
        "auto",
    }:
        raise ConfigError("Production calibration supports verified CPU only")
    try:
        return CalibrationConfig.model_validate(settings), runtime
    except ValidationError as exc:
        raise ConfigError("Invalid calibration settings") from exc


def calibrate_run(
    run_dir: Path, options: CalibrationOptions | None = None, *, backend="nbis"
) -> dict:
    from fplink.protocol.attack import finalize_attack

    run = run_dir.absolute()
    options = options or CalibrationOptions()
    prepared, protocol, enrolled, record, private = load_enrollment(
        run, backend=backend
    )
    settings, runtime = calibration_settings(run, options)
    if backend == "nbis":
        provider = NbisBackend(
            (options.nbis_bin_dir or Path(record["paths"]["bin"])).absolute()
        )
    else:
        from fplink.backends.deepprint_scoring import DeepPrintScorer

        provider = DeepPrintScorer(
            enrolled.backend_fingerprint,
            options.score_block_size or runtime["score_block_size"],
            record.get("enrollment_recipe", {}).get("texture_weight"),
        )
    if settings.method == "fixed" and settings.backend_fixed_thresholds:
        if backend not in settings.backend_fixed_thresholds:
            raise ConfigError("Missing backend-specific fixed threshold")
        settings = settings.model_copy(
            update={"fixed_threshold": settings.backend_fixed_thresholds[backend]}
        )
    if provider.fingerprint()["identity"] != enrolled.backend_fingerprint:
        raise ResourceError("NBIS runtime does not match enrollment")
    request = {
        "recipe": "analysis-v1",
        "run": prepared.model_dump(),
        "enrollment_sha256": digest(run / f"enrollment.{backend}.json"),
        "settings": settings.model_dump(),
        "backend_fingerprint": enrolled.backend_fingerprint,
    }
    if not request["settings"].get("backend_fixed_thresholds"):
        request["settings"].pop("backend_fixed_thresholds", None)
    if backend != "nbis":
        request["backend"] = backend
        if record.get("enrollment_recipe", {}).get("texture_weight") is not None:
            request["texture_weight"] = record["enrollment_recipe"]["texture_weight"]
    if options.resume:
        if options.analysis_dir is None:
            raise ConfigError("Calibration --resume requires --analysis-dir")
        analysis = options.analysis_dir.absolute()
        saved_request = read_json(analysis / "request.json")
        if saved_request["scientific"] != request:
            raise ResourceError("Calibration readback settings/inputs changed")
        load_stage(analysis / "calibration", "calibration")
        decision = load_decision(analysis / "calibration/decision.json")
        if decision.policy:
            from fplink.protocol.attack import load_attack

            load_attack(analysis / f"attack/{backend}")
        return {
            "analysis_dir": str(analysis),
            "attack_dir": str(analysis / f"attack/{backend}")
            if decision.policy
            else None,
            "status": decision.status,
            "successful": decision.status == "complete",
            "action": "reused",
        }
    if options.analysis_dir is not None:
        raise ConfigError("--analysis-dir is a readback selector; use --resume")
    analysis = run / f"experiments/{backend}" / uuid4().hex
    safe_path(run, analysis)
    analysis.mkdir(parents=True)
    atomic_json(
        analysis / "request.json",
        {"schema_version": 1, "scientific": request, "runtime": runtime},
    )
    # Only calibration artifacts/truth are projected into the fitting service.
    cal_config, refs = load_export(private / "calibration")
    truth = truth_projection(run, "calibration")
    a_groups = {r["finger_id"]: r["record_id"] for r in truth if r["side"] == "a"}
    by_b = {r["record_id"]: r for r in truth if r["side"] == "b"}
    mates = {
        r.record_id: a_groups.get(by_b[r.record_id]["finger_id"]) for r in refs["b"]
    }
    with bundle(analysis / "calibration", run) as stage:
        scored = provider.score_matrix(
            refs["b"], refs["a"], stage / "scores.csv", workers=runtime["workers"]
        )
        matrix = load_scores(stage / "scores.csv", scored.model_dump())
        weight = getattr(cal_config, "texture_weight", None)
        input_model = CalibrationInput if weight is None else WeightedCalibrationInput
        data = input_model(
            **({"texture_weight": weight} if weight is not None else {}),
            scores=matrix,
            mates=mates,
            intended_known=sum(r["membership"] == "overlap" for r in by_b.values()),
            intended_unknown=sum(r["membership"] == "b_only" for r in by_b.values()),
            backend_fingerprint=enrolled.backend_fingerprint,
            complete=cal_config.exported == cal_config.intended,
        )
        decision = fit_threshold(data, settings)
        atomic_json(stage / "input.json", data.model_dump(mode="json"))
        atomic_json(stage / "decision.json", decision.model_dump(mode="json"))
        seal_stage(stage, "calibration", {"request_id": fingerprint(request)})
    # The calibration decision is sealed before the test export is opened.
    if decision.policy:
        finalize_attack(
            run / f"attack/{backend}", decision, analysis / f"attack/{backend}"
        )
    return {
        "analysis_dir": str(analysis),
        "attack_dir": str(analysis / f"attack/{backend}") if decision.policy else None,
        "status": decision.status,
        "successful": decision.status == "complete",
        "action": "calibrated",
    }
