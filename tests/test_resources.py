"""Phase 2 AC-004..007, AC-019, AC-020: catalog and operational history."""

import pytest

from fplink.config import resolve_config
from fplink.errors import ResourceError
from fplink.resources import ResourceResult, ResourceStore, summarize
from fplink.workspace import initialize_workspace


def test_operation_preserves_setup_snapshot(tmp_path):
    config = resolve_config(overrides={"runtime": {"work_dir": tmp_path / "work"}})
    setup = initialize_workspace(config)
    original = setup.snapshot_path.read_bytes()
    changed = resolve_config(
        overrides={
            "runtime": {"work_dir": setup.work_dir, "offline": True},
            "backends": ["deepprint"],
        }
    )
    store = ResourceStore(setup.work_dir)
    with store.operation(changed, "test"):
        assert store.operation_path.joinpath("config.resolved.yaml").is_file()
        asset = store.destination("downloads", "example")
        asset.write_text("data")
        store.save("example", {"asset": asset})
    assert setup.snapshot_path.read_bytes() == original
    assert store.cached("example")
    asset.write_text("corrupted")
    assert store.cached("example") is None


def test_guard_and_failed_operation_cleanup(tmp_path):
    config = resolve_config(overrides={"runtime": {"work_dir": tmp_path / "work"}})
    store = ResourceStore(config.runtime.work_dir)
    with store.operation(config, "outer"):
        with pytest.raises(ResourceError, match="Another resource operation"):
            with ResourceStore(store.work).operation(config, "inner"):
                pass
    assert not (store.work / ".resources.guard").exists()
    with pytest.raises(ValueError):
        with store.operation(config, "failure"):
            raise ValueError("deliberate")
    assert not (store.work / ".resources.guard").exists()


def test_input_inside_workspace_requires_catalog(tmp_path):
    work = tmp_path / "work"
    work.mkdir()
    archive = work / "input.zip"
    archive.touch()
    config = resolve_config(
        overrides={"runtime": {"work_dir": work}, "resources": {"archive": archive}}
    )
    with pytest.raises(ResourceError, match="not a validated managed"):
        with ResourceStore(work).operation(config, "test"):
            pass
    assert sorted(work.iterdir()) == [archive]


@pytest.mark.parametrize("allow_partial", [True, False])
def test_partial_policy(allow_partial):
    result = summarize(
        [
            ResourceResult(resource="nbis", state="installed"),
            ResourceResult(resource="deepprint", state="blocked"),
        ],
        allow_partial=allow_partial,
    )
    assert result.status == "partial" and result.successful == allow_partial
    assert not summarize(
        [ResourceResult(resource="nbis", state="blocked")], allow_partial=True
    ).successful
    assert not summarize(
        [ResourceResult(resource="nbis", state="installed")],
        allow_partial=True,
        verify=True,
    ).successful


def test_catalog_corruption_and_symlink_no_writes(tmp_path):
    config = resolve_config(overrides={"runtime": {"work_dir": tmp_path / "work"}})
    config.runtime.work_dir.mkdir()
    path = config.runtime.work_dir / "resources.lock.json"
    path.write_text("not json")
    with pytest.raises(ResourceError, match="catalog"):
        with ResourceStore(config.runtime.work_dir).operation(config, "test"):
            pass
    assert list(config.runtime.work_dir.iterdir()) == [path]
    path.unlink()
    path.symlink_to(tmp_path / "elsewhere")
    with pytest.raises(ResourceError, match="symlink"):
        ResourceStore(config.runtime.work_dir)


def test_malformed_record_rejected_before_mutation(tmp_path):
    import json

    from fplink.resource_io import manifest

    work = tmp_path / "work"
    work.mkdir()
    asset = tmp_path / "asset"
    asset.write_text("valid external contents")
    record = {
        "resource": "nbis",
        "paths": {"bin": str(asset)},
        "manifests": {"bin": manifest(asset)},
        "external": True,
    }
    (work / "resources.lock.json").write_text(
        json.dumps({"version": 1, "resources": {"nbis": record}, "blockers": {}})
    )
    config = resolve_config(overrides={"runtime": {"work_dir": work}})
    with pytest.raises(ResourceError, match="catalog"):
        with ResourceStore(work).operation(config, "test"):
            pytest.fail("malformed catalog entered operation")
    assert len(list(work.iterdir())) == 1


def test_stale_sample_does_not_invalidate_installation(tmp_path, monkeypatch):
    from fplink.resources import evidence_current

    config = resolve_config(overrides={"runtime": {"work_dir": tmp_path / "work"}})
    store = ResourceStore(config.runtime.work_dir)
    monkeypatch.setattr(store, "cached", lambda _: {"fingerprint": "dataset"})
    record = {
        "fingerprint": "backend",
        "evidence": {
            "backend_fingerprint": "backend",
            "dataset_fingerprint": "dataset",
            "device": "auto",
            "workers": 4,
            "output_dir": str(tmp_path / "missing"),
            "artifact_manifest": {"missing": "digest"},
        },
    }
    assert not evidence_current(config, store, record)
    assert not config.runtime.work_dir.exists()
