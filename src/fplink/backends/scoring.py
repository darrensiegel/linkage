"""Phase 3 AC-016, AC-017, AC-019: template-only ordered BOZORTH3 scores."""

from __future__ import annotations

import csv
import os
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Literal
from uuid import uuid4

from fplink.artifacts import guard
from fplink.backends.base import TemplateRef
from fplink.backends.nbis import NbisBackend, validate_xyt
from fplink.config import Model
from fplink.errors import ConfigError, ResourceError
from fplink.resource_io import atomic_json, digest, redact, run_checked, safe_path


class ScoreMatrixResult(Model):
    schema_version: Literal[1] = 1
    status: Literal["complete", "incomplete", "empty"]
    shape: list[int]
    probe_ids: list[str]
    gallery_ids: list[str]
    metric: Literal["BOZORTH3 similarity"] = "BOZORTH3 similarity"
    higher_is_more_similar: Literal[True] = True
    backend_fingerprint: str
    failed_pairs: int
    elapsed_seconds: float
    workers: int
    csv_sha256: str
    matching_wall_seconds: float = 0
    matcher_process_seconds: float = 0
    successful_comparisons: int = 0
    attempted_comparisons: int = 0


def score_matrix(
    backend: NbisBackend,
    probes: list[TemplateRef],
    gallery: list[TemplateRef],
    output_path: Path,
    *,
    workers: int = 1,
) -> ScoreMatrixResult:
    if workers < 1:
        raise ConfigError("Scoring workers must be positive")
    for side in (probes, gallery):
        if len({r.record_id for r in side}) != len(side):
            raise ResourceError("Duplicate opaque record ID in matrix inputs")
    identity = backend.fingerprint()["identity"]
    if any(ref.compatibility_fingerprint != identity for ref in [*probes, *gallery]):
        raise ResourceError("Incompatible template/backend fingerprints")
    safe_path(Path(output_path.absolute().anchor), output_path.absolute())
    output_path = output_path.absolute()
    metadata = output_path.with_suffix(output_path.suffix + ".json")
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with guard(output_path.parent / ("." + output_path.name + ".guard")):
        if output_path.exists() or metadata.exists():
            raise ResourceError("Scoring output exists; choose a new output")
        invalid = {}
        for ref in [*probes, *gallery]:
            try:
                validate_xyt(ref.path)
                if digest(ref.path) != ref.sha256:
                    raise ResourceError("Template hash mismatch")
            except (ResourceError, OSError, ValueError) as exc:
                invalid[(ref.record_id, str(ref.path))] = redact(str(exc))
        started = time.monotonic()
        temporary = output_path.parent / (".scores-" + uuid4().hex)
        failed = 0
        durations: list[tuple[float, float]] = []

        def pair(inputs):
            probe, candidate = inputs
            try:
                for ref in (probe, candidate):
                    error = invalid.get((ref.record_id, str(ref.path)))
                    if error:
                        raise ResourceError(error)
                    if digest(ref.path) != ref.sha256:
                        raise ResourceError("Template changed during scoring")
                command = [
                    str(backend.bin_dir / "bozorth3"),
                    str(probe.path),
                    str(candidate.path),
                ]
                match_start = time.monotonic()
                try:
                    score = int(run_checked(command, timeout=120).strip())
                finally:
                    durations.append((match_start, time.monotonic()))
                if score < 0:
                    raise ResourceError("Invalid negative BOZORTH3 score")
                return {
                    "probe_id": probe.record_id,
                    "gallery_id": candidate.record_id,
                    "score": score,
                    "status": "success",
                    "error_code": "",
                }
            except (ResourceError, OSError, ValueError) as exc:
                return {
                    "probe_id": probe.record_id,
                    "gallery_id": candidate.record_id,
                    "score": None,
                    "status": "failed",
                    "error_code": redact(str(exc)),
                }

        try:
            with (
                temporary.open("w", newline="") as stream,
                ThreadPoolExecutor(max_workers=workers) as executor,
            ):
                writer = csv.DictWriter(
                    stream,
                    fieldnames=[
                        "probe_id",
                        "gallery_id",
                        "score",
                        "status",
                        "error_code",
                    ],
                )
                writer.writeheader()
                for probe in probes:
                    for row in executor.map(
                        pair, ((probe, candidate) for candidate in gallery)
                    ):
                        failed += row["status"] == "failed"
                        writer.writerow(row)
                stream.flush()
                os.fsync(stream.fileno())
            if backend.fingerprint()["identity"] != identity:
                raise ResourceError("NBIS tools changed during scoring")
            status = (
                "empty"
                if not probes or not gallery
                else "incomplete"
                if failed
                else "complete"
            )
            result = ScoreMatrixResult(
                status=status,
                shape=[len(probes), len(gallery)],
                probe_ids=[r.record_id for r in probes],
                gallery_ids=[r.record_id for r in gallery],
                backend_fingerprint=identity,
                failed_pairs=failed,
                elapsed_seconds=time.monotonic() - started,
                workers=workers,
                csv_sha256=digest(temporary),
                matching_wall_seconds=max((end for _, end in durations), default=0)
                - min((start for start, _ in durations), default=0),
                matcher_process_seconds=sum(end - start for start, end in durations),
                successful_comparisons=len(probes) * len(gallery) - failed,
                attempted_comparisons=len(probes) * len(gallery),
            )
            os.rename(temporary, output_path)
            atomic_json(metadata, result.model_dump(mode="json"))
            return result
        finally:
            temporary.unlink(missing_ok=True)
