"""Phase 3 AC-012, AC-015, AC-016: enrollment and template contracts."""

from pathlib import Path
from typing import Any, Literal, Protocol

from pydantic import Field

from fplink.config import Model
from fplink.datasets.manifest import Capture


class CaptureInput(Model):
    path: Path
    capture: Capture


class TemplateRef(Model):
    record_id: str = Field(pattern=r"^[0-9a-f]{32}$")
    path: Path
    sha256: str = Field(pattern=r"^[0-9a-f]{64}$")
    compatibility_fingerprint: str = Field(pattern=r"^[0-9a-f]{64}$")


class ExtractionResult(Model):
    schema_version: Literal[1] = 1
    status: Literal["success", "failed"]
    source_sha256: str
    backend_fingerprint: str
    template_sha256: str | None = None
    minutiae_count: int = 0
    error_code: str | None = None
    elapsed_seconds: float = 0
    template_bytes: int = 0
    cached: bool = False


class TemplateScorer(Protocol):
    """Dataset-neutral template matching boundary."""

    def fingerprint(self) -> dict: ...

    def score_matrix(
        self,
        probes: list[TemplateRef],
        gallery: list[TemplateRef],
        output_path: Path,
        *,
        workers: int = 1,
    ) -> Any: ...


class NeuralExtractionResult(Model):
    schema_version: Literal[2] = 2
    backend: Literal["deepprint"] = "deepprint"
    dimension: Literal[512] = 512
    dtype: Literal["float32"] = "float32"
    status: Literal["success", "failed"]
    source_sha256: str
    backend_fingerprint: str
    template_sha256: str | None = None
    error_code: str | None = None
    elapsed_seconds: float = 0
    template_bytes: int = 0
    cached: bool = False
