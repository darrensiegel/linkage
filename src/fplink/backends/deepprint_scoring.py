"""Validated fixed-length templates and exact template-only matching; no torch."""

import ast
import csv
import math
import time
from pathlib import Path
from typing import Literal

import numpy as np

from fplink.config import Model
from fplink.errors import ResourceError
from fplink.resource_io import atomic_json, digest

METRIC = "DeepPrint branch-concatenated dot product"
WEIGHTED_METRIC = "DeepPrint weighted branch dot product"
RECIPE = "deepprint-texminu-512-dot-v1"


class NeuralScoreResult(Model):
    texture_weight: float | None = None
    schema_version: Literal[2] = 2
    status: Literal["complete", "incomplete", "empty"]
    shape: list[int]
    probe_ids: list[str]
    gallery_ids: list[str]
    metric: Literal[
        "DeepPrint branch-concatenated dot product",
        "DeepPrint weighted branch dot product",
    ] = METRIC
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


def read_numeric_template(path: Path, dtype: str, shape: tuple[int, ...]):
    size = math.prod(shape) * np.dtype(dtype).itemsize
    if (
        path.is_symlink()
        or path.stat().st_nlink != 1
        or not size <= path.stat().st_size <= size + 524
    ):
        raise ValueError("Invalid template file size/link")
    with path.open("rb") as stream:
        if stream.read(6) != b"\x93NUMPY":
            raise ValueError("Expected NPY format")
        version = stream.read(2)
        if version not in {b"\x01\x00", b"\x02\x00"}:
            raise ValueError("Unsupported NPY version")
        length_size = 2 if version == b"\x01\x00" else 4
        header_length = int.from_bytes(stream.read(length_size), "little")
        if not 0 < header_length <= 512:
            raise ValueError("Invalid NPY header length")
        header = ast.literal_eval(stream.read(header_length).decode("ascii"))
        if (
            not isinstance(header, dict)
            or set(header) != {"descr", "fortran_order", "shape"}
            or header["descr"] != dtype
            or header["fortran_order"] is not False
            or header["shape"] != shape
        ):
            raise ValueError("Invalid NPY header geometry")
        payload = stream.read(size + 1)
        if len(payload) != size:
            raise ValueError("Invalid/trailing template payload")
        return np.frombuffer(payload, dtype=dtype).reshape(shape).copy()


def validate_vector(path: Path):
    try:
        vector = read_numeric_template(path, "<f4", (512,))
        if (
            vector.dtype.str != "<f4"
            or vector.shape != (512,)
            or not np.isfinite(vector).all()
            or not np.allclose(
                [np.linalg.norm(vector[:256]), np.linalg.norm(vector[256:])],
                [1, 1],
                atol=1e-4,
                rtol=0,
            )
            or abs(float(np.linalg.norm(vector)) - math.sqrt(2)) > 2e-4
        ):
            raise ValueError("Invalid DeepPrint vector geometry/norm/dtype")
        return vector
    except (OSError, ValueError, TypeError, SyntaxError, UnicodeError) as exc:
        raise ResourceError("Invalid DeepPrint numeric template") from exc


def branch_score(a, b, alpha=None):
    if alpha is None:
        return float(np.sum(a * b, dtype=np.float32))
    texture = np.sum(a[:256] * b[:256], dtype=np.float32)
    minutiae = np.sum(a[256:] * b[256:], dtype=np.float32)
    return float(np.float32(alpha) * texture + np.float32(1 - alpha) * minutiae)


class DeepPrintScorer:
    recipe = RECIPE
    validate = staticmethod(validate_vector)
    compare = staticmethod(branch_score)
    result_model = NeuralScoreResult

    @property
    def metric(self):
        return METRIC if self.texture_weight is None else WEIGHTED_METRIC

    def __init__(
        self, identity: str, block_size: int = 256, texture_weight: float | None = None
    ):
        if block_size < 1:
            raise ResourceError("Score block size must be positive")
        if texture_weight is not None and (
            not math.isfinite(texture_weight) or not 0 <= texture_weight <= 1
        ):
            raise ResourceError("Invalid branch weight")
        self.texture_weight = texture_weight
        self.identity = identity
        self.block_size = block_size

    def fingerprint(self):
        return {
            "identity": self.identity,
            "metric": self.metric,
            **(
                {"texture_weight": self.texture_weight}
                if self.texture_weight is not None
                else {}
            ),
            "recipe": self.recipe,
            "higher_is_more_similar": True,
        }

    def score_matrix(self, probes, gallery, output_path, *, workers=1):
        started = time.monotonic()
        output_path = Path(output_path)
        metadata = output_path.with_suffix(output_path.suffix + ".json")
        if output_path.exists() or metadata.exists():
            raise ResourceError("Scoring output already exists")
        if any(
            len({r.record_id for r in side}) != len(side) for side in (probes, gallery)
        ):
            raise ResourceError("Duplicate score record IDs")
        if any(
            r.compatibility_fingerprint != self.identity for r in [*probes, *gallery]
        ):
            raise ResourceError("Incompatible encoder templates")
        output_path.parent.mkdir(parents=True, exist_ok=True)
        failed = 0
        matching = 0.0

        def load(ref):
            try:
                if digest(ref.path) != ref.sha256:
                    raise ResourceError("Template changed")
                return self.validate(ref.path)
            except (OSError, ResourceError):
                return None

        with output_path.open("x", newline="") as stream:
            writer = csv.DictWriter(
                stream,
                fieldnames=["probe_id", "gallery_id", "score", "status", "error_code"],
            )
            writer.writeheader()
            # One probe at a time keeps CSV order and bounds tensor memory. Gallery
            # blocks avoid a dense all-pairs allocation. Per-row reduction is the
            # same float32 operation in calibration and attack, independent of block size.
            for probe in probes:
                pv = load(probe)
                for offset in range(0, len(gallery), self.block_size):
                    refs = gallery[offset : offset + self.block_size]
                    vectors = [load(ref) for ref in refs]
                    tick = time.monotonic()
                    scores = [
                        self.compare(pv, v, self.texture_weight)
                        if pv is not None and v is not None
                        else None
                        for v in vectors
                    ]
                    matching += time.monotonic() - tick
                    for ref, score in zip(refs, scores, strict=True):
                        valid = score is not None and math.isfinite(score)
                        failed += not valid
                        writer.writerow(
                            {
                                "probe_id": probe.record_id,
                                "gallery_id": ref.record_id,
                                "score": score if valid else None,
                                "status": "success" if valid else "failed",
                                "error_code": "" if valid else "invalid_template",
                            }
                        )
        count = len(probes) * len(gallery)
        result = self.result_model(
            texture_weight=self.texture_weight,
            metric=self.metric,
            status="empty" if not count else "incomplete" if failed else "complete",
            shape=[len(probes), len(gallery)],
            probe_ids=[r.record_id for r in probes],
            gallery_ids=[r.record_id for r in gallery],
            backend_fingerprint=self.identity,
            failed_pairs=failed,
            elapsed_seconds=time.monotonic() - started,
            workers=workers,
            csv_sha256=digest(output_path),
            matching_wall_seconds=matching,
            successful_comparisons=count - failed,
            attempted_comparisons=count,
        )
        atomic_json(metadata, result.model_dump(mode="json"))
        return result
