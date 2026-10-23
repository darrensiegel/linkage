"""AC-012 through AC-015, AC-017: workspace lifecycle and preservation."""

import os
from pathlib import Path

import pytest

from fplink.config import resolve_config, serialize_config
from fplink.errors import WorkspaceError
from fplink.workspace import DIRECTORIES, initialize_workspace


def configuration(tmp_path, **overrides):
    return resolve_config(
        overrides={"runtime": {"work_dir": tmp_path / "work", **overrides}}
    )


def test_initialize_repeat_and_reload(tmp_path):
    config = configuration(tmp_path)
    result = initialize_workspace(config)
    assert result.changed
    assert {p.name for p in result.work_dir.iterdir()} == {
        *DIRECTORIES,
        "config.resolved.yaml",
    }
    sentinel = result.work_dir / "cache" / "existing"
    sentinel.write_text("preserve me")
    assert resolve_config(result.snapshot_path) == config
    assert not initialize_workspace(config).changed
    assert sentinel.read_text() == "preserve me"


def test_snapshot_conflict_preserves_everything(tmp_path):
    result = initialize_workspace(configuration(tmp_path))
    before = result.snapshot_path.read_bytes()
    with pytest.raises(WorkspaceError, match="Different settings"):
        initialize_workspace(configuration(tmp_path, workers=2))
    assert result.snapshot_path.read_bytes() == before


@pytest.mark.parametrize("name", ["downloads", "config.resolved.yaml"])
def test_preflight_collision(tmp_path, name):
    config = configuration(tmp_path)
    work = config.runtime.work_dir
    work.mkdir()
    target = work / name
    if name == "downloads":
        target.write_text("existing")
    else:
        target.mkdir()
    with pytest.raises(WorkspaceError):
        initialize_workspace(config)
    assert {p.name for p in work.iterdir()} == {name}


@pytest.mark.parametrize("name", ["downloads", "config.resolved.yaml"])
def test_reserved_symlinks_rejected(tmp_path, name):
    config = configuration(tmp_path)
    config.runtime.work_dir.mkdir()
    (config.runtime.work_dir / name).symlink_to(tmp_path / "absent")
    with pytest.raises(WorkspaceError, match="symlink"):
        initialize_workspace(config)


@pytest.mark.parametrize("where", ["same", "inside", "contains"])
def test_dataset_overlap(tmp_path, where):
    dataset = tmp_path / "data"
    dataset.mkdir()
    work = {"same": dataset, "inside": dataset / "work", "contains": tmp_path}[where]
    config = resolve_config(
        overrides={"dataset": {"root": dataset}, "runtime": {"work_dir": work}}
    )
    with pytest.raises(WorkspaceError, match="overlap"):
        initialize_workspace(config)
    assert list(dataset.iterdir()) == []


def test_manifest_inside_workspace_rejected(tmp_path):
    work = tmp_path / "work"
    work.mkdir()
    manifest = work / "manifest.csv"
    manifest.touch()
    config = resolve_config(
        overrides={"dataset": {"manifest": manifest}, "runtime": {"work_dir": work}}
    )
    with pytest.raises(WorkspaceError, match="contains input"):
        initialize_workspace(config)
    assert list(work.iterdir()) == [manifest]


def test_malformed_snapshot_preserved(tmp_path):
    config = configuration(tmp_path)
    config.runtime.work_dir.mkdir()
    snapshot = config.runtime.work_dir / "config.resolved.yaml"
    snapshot.write_text("invalid: [")
    with pytest.raises(WorkspaceError, match="Cannot reuse"):
        initialize_workspace(config)
    assert snapshot.read_text() == "invalid: ["
    assert not (config.runtime.work_dir / "downloads").exists()


def test_write_failure_then_retry(tmp_path, monkeypatch):
    config = configuration(tmp_path)
    original = Path.mkdir

    def denied(path, *args, **kwargs):
        if path.name == "cache":
            raise PermissionError(13, "Permission denied")
        return original(path, *args, **kwargs)

    with monkeypatch.context() as patch:
        patch.setattr(Path, "mkdir", denied)
        with pytest.raises(WorkspaceError, match="permissions"):
            initialize_workspace(config)
    assert not (config.runtime.work_dir / "config.resolved.yaml").exists()
    assert initialize_workspace(config).changed


def test_publication_failure_cleans_temporary(tmp_path, monkeypatch):
    config = configuration(tmp_path)

    def denied(*args):
        raise PermissionError(13, "Permission denied")

    monkeypatch.setattr(os, "link", denied)
    with pytest.raises(WorkspaceError):
        initialize_workspace(config)
    assert not list(config.runtime.work_dir.glob(".config-*.part"))
    assert not (config.runtime.work_dir / "config.resolved.yaml").exists()


@pytest.mark.parametrize("same", [True, False])
def test_destination_appeared_race(tmp_path, monkeypatch, same):
    config = configuration(tmp_path)
    original = os.link

    def race(source, destination):
        other = config if same else configuration(tmp_path, workers=2)
        destination.write_text(serialize_config(other))
        original(source, destination)

    monkeypatch.setattr(os, "link", race)
    if same:
        assert initialize_workspace(config).snapshot_path.exists()
    else:
        with pytest.raises(WorkspaceError, match="Different settings"):
            initialize_workspace(config)
    assert not list(config.runtime.work_dir.glob(".config-*.part"))
