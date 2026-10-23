"""Phase 2 AC-015..017: genuine asset requirements and isolated environment checks."""

import importlib
import sys

import pytest

from fplink.backends import deepprint
from fplink.config import resolve_config
from fplink.errors import ResourceBlocked, ResourceError
from fplink.resources import ResourceStore


def test_invalid_model_or_source_never_loaded(tmp_path):
    checkpoint = tmp_path / "model.pyt"
    checkpoint.write_text("<html>quota</html>")
    with pytest.raises(ResourceError, match="HTML"):
        deepprint.validate_checkpoint(checkpoint)
    checkpoint.write_bytes(b"random embeddings are not pretrained weights")
    with pytest.raises(ResourceError, match="differs"):
        deepprint.validate_checkpoint(checkpoint)
    with pytest.raises(ResourceError, match="source differs"):
        deepprint.validate_source(tmp_path)


def test_neural_import_is_isolated():
    before = set(sys.modules)
    importlib.reload(deepprint)
    assert not ({"torch", "numpy", "torchvision"} & (set(sys.modules) - before))


def test_unsupported_platform_does_not_download(tmp_path, monkeypatch):
    monkeypatch.setattr("platform.system", lambda: "Darwin")
    config = resolve_config(overrides={"runtime": {"work_dir": tmp_path / "work"}})
    store = ResourceStore(config.runtime.work_dir)
    with (
        store.operation(config, "test"),
        pytest.raises(ResourceBlocked, match="Linux x86"),
    ):
        deepprint.prepare(config, store)
    assert not list((store.work / "environments").iterdir())


def test_environment_change_invalidates_readiness(monkeypatch):
    from fplink.resources import definitions

    monkeypatch.setattr(deepprint, "environment_inventory", lambda _: "changed")
    monkeypatch.setattr(deepprint, "validate_source", lambda _: None)
    record = {
        "worker_lock_sha256": deepprint.digest(deepprint.LOCK),
        "worker_sha256": deepprint.digest(deepprint.WORKER),
        "worker_python": "python",
        "environment_inventory": "original",
        "revision": definitions()["deepprint"]["revision"],
        "checkpoint_sha256": definitions()["deepprint"]["checkpoint_sha256"],
        "paths": {"source": "/source"},
    }
    with pytest.raises(ResourceError, match="environment changed"):
        deepprint.check(record)


def test_upstream_pin_change_invalidates_cached_assets(tmp_path, monkeypatch):
    from fplink.resources import definitions

    definition = definitions()["deepprint"]
    config = resolve_config(
        overrides={"runtime": {"work_dir": tmp_path / "work", "offline": True}}
    )
    store = ResourceStore(config.runtime.work_dir)
    old = {
        "revision": "old-revision",
        "checkpoint_sha256": definition["checkpoint_sha256"],
        "worker_lock_sha256": deepprint.digest(deepprint.LOCK),
        "worker_sha256": deepprint.digest(deepprint.WORKER),
    }
    monkeypatch.setattr(store, "cached", lambda _: old)
    monkeypatch.setattr("platform.system", lambda: "Linux")
    monkeypatch.setattr("platform.machine", lambda: "x86_64")
    monkeypatch.setattr("shutil.which", lambda _: "/uv")
    with store.operation(config, "test"), pytest.raises(ResourceError, match="Offline"):
        deepprint.prepare(config, store)


def test_worker_only_change_reuses_assets_and_environment(tmp_path, monkeypatch):
    from fplink.resources import definitions

    definition = definitions()["deepprint"]
    config = resolve_config(
        overrides={"runtime": {"work_dir": tmp_path / "work", "offline": True}}
    )
    store = ResourceStore(config.runtime.work_dir)
    cached = {
        "resource": "deepprint",
        "paths": {"source": "/source", "checkpoint": "/weights"},
        "external": False,
        "revision": definition["revision"],
        "checkpoint_sha256": definition["checkpoint_sha256"],
        "worker_lock_sha256": deepprint.digest(deepprint.LOCK),
        "worker_sha256": "old-worker",
        "evidence": {"old": True},
    }
    monkeypatch.setattr(store, "cached", lambda _: cached)
    monkeypatch.setattr(deepprint, "validate_source", lambda _: None)
    monkeypatch.setattr(deepprint, "check", lambda _: None)
    saved = []
    monkeypatch.setattr(
        store, "save", lambda key, paths, **metadata: saved.append(metadata) or metadata
    )
    result = deepprint.prepare(config, store)
    assert result["worker_sha256"] == deepprint.digest(deepprint.WORKER)
    assert "evidence" not in result and len(saved) == 1
    assert not config.runtime.work_dir.exists()
