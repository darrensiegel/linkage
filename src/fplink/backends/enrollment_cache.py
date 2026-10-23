"""Phase 3 AC-015, AC-021, AC-022: hash-checked success-only template reuse."""

from __future__ import annotations

import shutil
from pathlib import Path
from uuid import uuid4

from pydantic import ValidationError

from fplink.artifacts import bundle, guard, read_json, seal, verify_files
from fplink.backends.base import CaptureInput, ExtractionResult
from fplink.backends.nbis import PREPROCESSING, NbisBackend, validate_xyt
from fplink.errors import ResourceError
from fplink.resource_io import atomic_json, digest, fingerprint, safe_path


def extract_cached(
    backend: NbisBackend,
    sample: CaptureInput,
    cache: Path,
    diagnostics: Path,
    expected: str,
):
    key = fingerprint(
        {
            "source": sample.capture.source_sha256,
            "backend": expected,
            "recipe": PREPROCESSING,
            "width": sample.capture.width,
            "height": sample.capture.height,
            "dpi": sample.capture.dpi,
        }
    )
    safe_path(Path(sample.path.anchor), sample.path.absolute())
    # Recheck raw input even for a cache hit: a changed slot cannot become successful.
    try:
        if digest(sample.path) != sample.capture.source_sha256:
            raise ResourceError("Selected source hash changed")
    except (OSError, ResourceError) as exc:
        return ExtractionResult(
            status="failed",
            source_sha256=sample.capture.source_sha256,
            backend_fingerprint=expected,
            error_code=str(exc),
        ), None
    safe_path(Path(cache.absolute().anchor), cache.absolute())
    directory = safe_path(cache, cache / key)
    directory.mkdir(parents=True, exist_ok=True)
    with guard(directory / ".cache.guard"):
        for entry in sorted(directory.iterdir()):
            if entry.name.startswith(".") or not entry.is_dir():
                continue
            try:
                info = read_json(safe_path(cache, entry / "entry.json"))
                if info["key"] != key:
                    continue
                verify_files(entry, info["files"])
                result = ExtractionResult.model_validate(
                    read_json(entry / "result.json")
                )
                if (
                    result.status != "success"
                    or result.backend_fingerprint != expected
                    or result.source_sha256 != sample.capture.source_sha256
                ):
                    continue
                template = safe_path(cache, entry / "template.xyt")
                validate_xyt(template, sample.capture.width, sample.capture.height)
                if digest(template) != result.template_sha256:
                    continue
                return result.model_copy(update={"cached": True}), template
            except (
                ResourceError,
                OSError,
                ValueError,
                KeyError,
                TypeError,
                ValidationError,
            ):
                continue  # Preserve corrupt entries; a new entry must stand on its own.
        result = backend.extract(sample, diagnostics)
        if result.backend_fingerprint != expected:
            raise ResourceError("Backend identity changed; prepare a new run")
        if (
            result.status == "success"
            and digest(sample.path) != sample.capture.source_sha256
        ):
            result = ExtractionResult(
                status="failed",
                source_sha256=sample.capture.source_sha256,
                backend_fingerprint=expected,
                error_code="Selected source changed during extraction",
            )
        destination = directory / uuid4().hex
        with bundle(destination, cache) as stage:
            atomic_json(stage / "result.json", result.model_dump(mode="json"))
            if result.status == "success":
                shutil.copyfile(diagnostics / "template.xyt", stage / "template.xyt")
            seal(stage, "entry.json", key=key)
        return (
            result,
            destination / "template.xyt" if result.status == "success" else None,
        )
