"""Phase 4 AC-009..012: standalone linkage. No run or truth loaders."""

from __future__ import annotations

import csv
import shutil
import time
from pathlib import Path
from typing import Literal

from pydantic import Field, ValidationError

from fplink.artifacts import bundle, write_rows
from fplink.backends.nbis import TOOLS, NbisBackend
from fplink.config import Model
from fplink.errors import ResourceError
from fplink.protocol.attack import IoMAttackConfig, load_attack
from fplink.protocol.search import (
    DecisionPolicy,
    Prediction,
    apply_policy,
    load_scores,
    summarize_search,
)
from fplink.protocol.stages import load_stage, model_json, seal_stage
from fplink.resource_io import atomic_json
from fplink.resources import platform_info


class LinkRuntime(Model):
    nbis_bin_dir: Path | None = None
    workers: int = Field(default=4, gt=0)
    offline: bool = True
    resume: bool = False
    score_block_size: int = Field(default=256, gt=0)


class LinkSummary(Model):
    schema_version: Literal[1] = 1
    status: Literal["complete", "incomplete"]
    package_id: str
    policy: DecisionPolicy
    backend_fingerprint: str
    backend_info: dict
    probe_ids: list[str]
    gallery_ids: list[str]
    failed_probes: int
    tie_probes: int
    timings: dict


def resolve_backend(runtime: LinkRuntime) -> NbisBackend:
    if runtime.nbis_bin_dir is not None:
        return NbisBackend(runtime.nbis_bin_dir.expanduser().absolute())
    paths = [shutil.which(name) for name in TOOLS]
    if any(path is None for path in paths):
        raise ResourceError(
            "Supply --nbis-bin-dir or put compatible NBIS tools on PATH; standalone link never bootstraps"
        )
    directories = {Path(path).parent for path in paths if path is not None}
    if len(directories) != 1:
        raise ResourceError("NBIS PATH tools must come from one compatible directory")
    return NbisBackend(directories.pop())


def read_predictions(path: Path) -> list[Prediction]:
    try:
        with path.open(newline="") as stream:
            reader = csv.DictReader(stream)
            if reader.fieldnames != list(Prediction.model_fields):
                raise ResourceError("Invalid prediction columns/order")
            rows = list(reader)
        result = []
        for row in rows:
            for key in (
                "predicted_a_record_id",
                "best_score",
                "runner_up_score",
                "threshold",
            ):
                row[key] = row[key] if row[key] != "" else None
            if row["accepted"] not in {"True", "False"}:
                raise ResourceError("Invalid accepted flag")
            result.append(Prediction.model_validate(row))
        return result
    except (OSError, ValidationError, ValueError) as exc:
        raise ResourceError("Invalid prediction artifact") from exc


def load_link(path: Path):
    root = path.parent if path.suffix == ".csv" else path
    stage = load_stage(root, "link", "result.json")
    summary = model_json(LinkSummary, root / "summary.json")
    predictions = read_predictions(root / "predictions.csv")
    matrix = load_scores(root / "scores.csv", model_json_score(root))
    expected = apply_policy(summarize_search(matrix), summary.policy)
    if (
        predictions != expected
        or summary.probe_ids != matrix.probe_ids
        or summary.gallery_ids != matrix.gallery_ids
    ):
        raise ResourceError("Predictions are inconsistent with ordered scores/policy")
    return stage, summary, predictions, matrix


def model_json_score(root):
    from fplink.artifacts import read_json
    from fplink.backends.deepprint_scoring import NeuralScoreResult
    from fplink.backends.iom_scoring import IoMScoreResult
    from fplink.backends.scoring import ScoreMatrixResult

    value = read_json(root / "scores.csv.json")
    model = {2: NeuralScoreResult, 3: IoMScoreResult}.get(
        value.get("schema_version"), ScoreMatrixResult
    )
    return model.model_validate(value).model_dump()


def link_package(
    attack_dir: Path, output: Path, runtime: LinkRuntime | None = None
) -> dict:
    started = time.monotonic()
    runtime = runtime or LinkRuntime()
    config, refs = load_attack(attack_dir)
    if isinstance(config, IoMAttackConfig):
        from fplink.backends.iom_scoring import IoMScorer

        backend = IoMScorer(config.compatibility_fingerprint, runtime.score_block_size)
    elif config.backend == "deepprint":
        from fplink.backends.deepprint_scoring import DeepPrintScorer

        backend = DeepPrintScorer(
            config.compatibility_fingerprint,
            runtime.score_block_size,
            getattr(config, "texture_weight", None),
        )
    else:
        backend = resolve_backend(runtime)
    info = backend.fingerprint()
    if info["identity"] != config.compatibility_fingerprint:
        raise ResourceError(
            "NBIS runtime fingerprint does not match finalized templates"
        )
    inputs = {
        "recipe": "link-v1",
        "package_id": config.package_id,
        "backend_fingerprint": info["identity"],
        "policy": config.policy.model_dump(),
    }
    output = output.absolute()
    if runtime.resume:
        saved, summary, _, _ = load_link(output)
        if saved.inputs != inputs:
            raise ResourceError("Link readback inputs/threshold changed")
        return {
            "output_dir": str(output),
            "status": summary.status,
            "successful": summary.status == "complete",
            "action": "reused",
        }
    with bundle(output, Path(output.anchor)) as stage:
        scored = backend.score_matrix(
            refs["b"], refs["a"], stage / "scores.csv", workers=runtime.workers
        )
        matrix = load_scores(stage / "scores.csv", scored.model_dump())
        summaries = summarize_search(matrix)
        predictions = apply_policy(summaries, config.policy)
        failed = sum(p.scoring_status != "success" for p in predictions)
        status = (
            "complete" if failed == 0 and config.coverage_complete else "incomplete"
        )
        with (stage / "predictions.csv").open("w", newline="") as stream:
            writer = csv.DictWriter(stream, fieldnames=list(Prediction.model_fields))
            writer.writeheader()
            writer.writerows(p.model_dump() for p in predictions)
        write_rows(
            stage / "failures.jsonl",
            [p.model_dump() for p in predictions if p.scoring_status != "success"],
        )
        timings = {
            "total_attack_seconds": time.monotonic() - started,
            "matching_wall_seconds": scored.matching_wall_seconds,
            "matcher_process_seconds": scored.matcher_process_seconds,
            "successful_comparisons": scored.successful_comparisons,
            "attempted_comparisons": scored.attempted_comparisons,
            "workers": runtime.workers,
            "score_block_size": runtime.score_block_size
            if config.backend == "deepprint"
            else None,
            "actual_device": "cpu",
            "template_bytes": sum(
                r.path.stat().st_size for side in refs.values() for r in side
            ),
            "platform": platform_info(),
        }
        elapsed = timings["total_attack_seconds"]
        timings["comparisons_per_attack_second"] = (
            scored.successful_comparisons / elapsed if elapsed > 0 else None
        )
        summary = LinkSummary(
            status=status,
            package_id=config.package_id,
            policy=config.policy,
            backend_fingerprint=info["identity"],
            backend_info=info,
            probe_ids=matrix.probe_ids,
            gallery_ids=matrix.gallery_ids,
            failed_probes=failed,
            tie_probes=sum(s.best_tie_count > 1 for s in summaries),
            timings=timings,
        )
        atomic_json(stage / "summary.json", summary.model_dump(mode="json"))
        seal_stage(stage, "link", inputs, "result.json")
    return {
        "output_dir": str(output),
        "status": status,
        "successful": status == "complete",
        "action": "linked",
    }
