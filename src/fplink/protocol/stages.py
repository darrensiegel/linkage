"""Phase 4 AC-007, AC-023, AC-024: sealed post-enrollment artifacts."""

from __future__ import annotations

from pathlib import Path
from typing import Any, Literal, TypeVar

from pydantic import ValidationError

from fplink.artifacts import checked_path, read_json, read_rows, verify_files
from fplink.config import Model
from fplink.errors import ResourceError
from fplink.resource_io import atomic_json, digest, fingerprint, safe_path

T = TypeVar("T", bound=Model)


def model_json(model: type[T], path: Path) -> T:
    try:
        return model.model_validate(read_json(path))
    except (ValidationError, OSError, ValueError, TypeError) as exc:
        raise ResourceError(f"Invalid {path.name} artifact") from exc


def exact_files(root: Path) -> dict[str, str]:
    safe_path(Path(root.absolute().anchor), root.absolute())
    files = {}
    for index, path in enumerate(root.rglob("*")):
        if index >= 20_000:
            raise ResourceError("Stage file-count limit exceeded")
        if path.is_symlink() or (not path.is_file() and not path.is_dir()):
            raise ResourceError("Unsafe stage entry")
        if path.is_file():
            if path.stat().st_nlink != 1:
                raise ResourceError("Stage artifacts must be independent copies")
            files[path.relative_to(root).as_posix()] = digest(path)
    return files


class StageManifest(Model):
    schema_version: Literal[1] = 1
    kind: str
    inputs: dict[str, Any]
    files: dict[str, str]
    identity: str


def seal_stage(
    root: Path, kind: str, inputs: dict, name: str = "manifest.json"
) -> StageManifest:
    content = {
        "schema_version": 1,
        "kind": kind,
        "inputs": inputs,
        "files": exact_files(root),
    }
    result = StageManifest(**content, identity=fingerprint(content))
    atomic_json(root / name, result.model_dump(mode="json"))
    return result


def load_stage(root: Path, kind: str, name: str = "manifest.json") -> StageManifest:
    result = model_json(StageManifest, root / name)
    if (
        result.kind != kind
        or fingerprint(result.model_dump(exclude={"identity"})) != result.identity
    ):
        raise ResourceError("Stage kind/identity mismatch")
    verify_files(root, result.files)
    actual = exact_files(root)
    actual.pop(name, None)
    if actual != result.files:
        raise ResourceError("Unexpected or changed stage files")
    return result


def load_enrollment(run: Path, *, backend="nbis"):
    from fplink.protocol.enrollment import enrollment_manifest, load_run

    prepared, protocol = load_run(run)
    enrollment = enrollment_manifest(read_json(run / f"enrollment.{backend}.json"))
    verify_files(run, enrollment.files)
    record = read_json(checked_path(run, enrollment.backend_record))
    # All paths below come from the validated immutable enrollment manifest.
    private = checked_path(run, enrollment.backend_record).parent
    if not all(
        str((private / name).relative_to(run)) in enrollment.files
        for name in ("results.jsonl", "timings.json")
    ):
        raise ResourceError("Missing sealed enrollment evidence")
    return prepared, protocol, enrollment, record, private


def truth_projection(run: Path, split: str) -> list[dict]:
    return [r for r in read_rows(run / "private/truth.jsonl") if r["split"] == split]
