"""Phase 3 AC-011, AC-021, AC-022: immutable local bundles and readback."""

from __future__ import annotations

import json
import os
import shutil
import uuid
from contextlib import contextmanager
from pathlib import Path
from typing import Any

from fplink.errors import ResourceError
from fplink.resource_io import atomic_json, digest, manifest, safe_path


def read_json(path: Path) -> Any:
    try:
        safe_path(path.parent, path)
        return json.loads(path.read_text())
    except (OSError, ValueError) as exc:
        raise ResourceError(f"Invalid JSON artifact: {path.name}") from exc


def write_rows(path: Path, rows: list[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("".join(json.dumps(row, sort_keys=True) + "\n" for row in rows))


def read_rows(path: Path) -> list[dict[str, Any]]:
    try:
        safe_path(path.parent, path)
        rows = [json.loads(line) for line in path.read_text().splitlines()]
        if not all(isinstance(row, dict) for row in rows):
            raise ValueError("object records required")
        return rows
    except (OSError, ValueError) as exc:
        raise ResourceError(f"Invalid JSONL artifact: {path.name}") from exc


def checked_path(root: Path, relative: str) -> Path:
    if not relative or Path(relative).is_absolute() or ".." in Path(relative).parts:
        raise ResourceError("Artifact reference must be a contained relative path")
    return safe_path(root, root / relative)


def verify_files(root: Path, hashes: dict[str, str]) -> None:
    if not hashes:
        raise ResourceError("Missing artifact integrity manifest")
    for relative, expected in hashes.items():
        path = checked_path(root, relative)
        if not path.is_file() or digest(path) != expected:
            raise ResourceError(
                f"Artifact changed or missing: {relative}; use a new run"
            )


@contextmanager
def guard(path: Path):
    safe_path(path.parent, path)
    try:
        path.mkdir()
    except FileExistsError as exc:
        raise ResourceError(
            f"Active or stale guard {path.name}; confirm no writer before recovery"
        ) from exc
    try:
        yield
    finally:
        path.rmdir()


@contextmanager
def bundle(destination: Path, root: Path):
    """Publish a fresh directory; never replace a completed bundle."""
    safe_path(root, destination)
    destination.parent.mkdir(parents=True, exist_ok=True)
    lock = destination.parent / ("." + destination.name + ".guard")
    with guard(lock):
        if destination.exists():
            raise ResourceError("Artifact destination exists; use a new run")
        stage = destination.parent / (".stage-" + uuid.uuid4().hex)
        stage.mkdir()
        try:
            yield stage
            manifest(stage)
            os.rename(stage, destination)
        finally:
            if stage.exists():
                shutil.rmtree(stage)


def seal(root: Path, name: str, **metadata: Any) -> dict[str, Any]:
    value = {"schema_version": 1, **metadata, "files": manifest(root)}
    atomic_json(root / name, value)
    return value
