"""Project-local workspace creation with non-destructive snapshot publication."""

from __future__ import annotations

import os
import tempfile
from dataclasses import dataclass
from pathlib import Path

from fplink.config import AppConfig, resolve_config, serialize_config
from fplink.errors import ConfigError, WorkspaceError

DIRECTORIES = ("downloads", "tools", "environments", "cache", "runs")
SNAPSHOT = "config.resolved.yaml"


@dataclass(frozen=True)
class WorkspaceResult:
    work_dir: Path
    snapshot_path: Path
    changed: bool


def _check_snapshot(path: Path, config: AppConfig) -> bool:
    if path.is_symlink():
        raise WorkspaceError(f"Snapshot must not be a symlink: {path}")
    if not path.exists():
        return False
    if not path.is_file():
        raise WorkspaceError(f"Snapshot must be a file: {path}")
    try:
        existing = resolve_config(path)
    except ConfigError as exc:
        raise WorkspaceError(
            f"Cannot reuse snapshot {path}; choose another workspace"
        ) from exc
    if existing != config:
        raise WorkspaceError(
            f"Different settings already exist at {path}; choose another workspace"
        )
    return True


def _check_inputs(config: AppConfig) -> None:
    work = config.runtime.work_dir
    directories = [
        config.dataset.root,
        config.resources.nbis_bin_dir,
        config.resources.source_dir,
    ]
    files = [
        config.dataset.manifest,
        config.resources.archive,
        config.resources.checkpoint,
    ]
    for path in directories:
        if path is not None and (
            work.is_relative_to(path) or path.is_relative_to(work)
        ):
            raise WorkspaceError(
                f"Workspace {work} overlaps input directory {path}; choose another workspace"
            )
    for path in files:
        if path is not None and path.is_relative_to(work):
            raise WorkspaceError(
                f"Workspace {work} contains input file {path}; choose another workspace"
            )


def initialize_workspace(config: AppConfig) -> WorkspaceResult:
    """Create only reserved directories and a matching snapshot; never overwrite."""
    # Revalidate caller-supplied models before any writes, including mutated objects.
    try:
        config = AppConfig.model_validate(config.model_dump(mode="python"))
    except (ValueError, OSError, RuntimeError) as exc:
        raise ConfigError(
            "Invalid workspace configuration; resolve configuration first"
        ) from exc
    work = config.runtime.work_dir
    snapshot = work / SNAPSHOT
    temporary: Path | None = None
    try:
        _check_inputs(config)
        paths = [work, *(work / name for name in DIRECTORIES)]
        for path in paths:
            if path.is_symlink():
                raise WorkspaceError(
                    f"Workspace directory must not be a symlink: {path}"
                )
            if path.exists() and not path.is_dir():
                raise WorkspaceError(
                    f"Workspace directory collides with a file: {path}"
                )
        # Detect an ancestor file before mkdir creates anything elsewhere.
        for parent in work.parents:
            if parent.exists() and not parent.is_dir():
                raise WorkspaceError(f"Workspace parent is not a directory: {parent}")
        snapshot_exists = _check_snapshot(snapshot, config)
        changed = not snapshot_exists or any(not path.exists() for path in paths)
        for path in paths:
            path.mkdir(parents=True, exist_ok=True)
        if not snapshot_exists:
            with tempfile.NamedTemporaryFile(
                mode="w",
                encoding="utf-8",
                prefix=".config-",
                suffix=".part",
                dir=work,
                delete=False,
            ) as stream:
                temporary = Path(stream.name)
                stream.write(serialize_config(config))
                stream.flush()
                os.fsync(stream.fileno())
            try:
                # Hard-link publication is atomic and refuses an existing destination.
                os.link(temporary, snapshot)
            except FileExistsError:
                _check_snapshot(snapshot, config)
        return WorkspaceResult(work, snapshot, changed)
    except OSError as exc:
        raise WorkspaceError(
            f"Cannot initialize workspace {work}: {exc.strerror or str(exc)}; "
            "check permissions and path collisions, then retry. Existing files were preserved."
        ) from exc
    finally:
        if temporary is not None:
            try:
                temporary.unlink(missing_ok=True)
            except OSError as exc:
                raise WorkspaceError(
                    f"Cannot remove temporary snapshot {temporary}; remove it before retrying"
                ) from exc
