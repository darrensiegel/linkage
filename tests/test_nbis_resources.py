"""Phase 2 AC-012..014: native prerequisite and binary boundaries."""

from pathlib import Path

import pytest

from fplink.backends import nbis
from fplink.config import resolve_config
from fplink.errors import ResourceBlocked, ResourceError
from fplink.resources import ResourceStore


def test_local_bin_requires_tools(tmp_path):
    config = resolve_config(overrides={"resources": {"nbis_bin_dir": tmp_path}})
    with pytest.raises(ResourceError, match="Missing NBIS"):
        nbis.inspect_local(config)


def test_readonly_bin_checks_arguments(tmp_path, monkeypatch):
    commands = []
    monkeypatch.setattr(
        nbis,
        "run_checked",
        lambda args, **kwargs: commands.append(args) or "NBIS 5.0.0",
    )
    nbis.check({"paths": {"bin": str(tmp_path)}})
    assert commands == [[str(tmp_path / name), "-version"] for name in nbis.TOOLS]
    assert not list(tmp_path.iterdir())


def test_missing_prerequisites_no_system_install(tmp_path, monkeypatch):
    config = resolve_config(overrides={"runtime": {"work_dir": tmp_path / "work"}})
    store = ResourceStore(config.runtime.work_dir)
    monkeypatch.setattr("platform.system", lambda: "Linux")
    monkeypatch.setattr("shutil.which", lambda _: None)
    with (
        store.operation(config, "test"),
        pytest.raises(ResourceBlocked, match="requires gcc"),
    ):
        nbis.prepare(config, store)
    assert not list((store.work / "tools").iterdir())


def test_malformed_successful_tool_output_is_resource_error(tmp_path, monkeypatch):
    from PIL import Image

    config = resolve_config(overrides={"runtime": {"work_dir": tmp_path / "work"}})
    store = ResourceStore(config.runtime.work_dir)
    inputs = []
    for i in (1, 2):
        path = tmp_path / f"sample{i}.tif"
        Image.new("L", (388, 374), i).save(path)
        inputs.append(path)
    monkeypatch.setattr(nbis, "samples", lambda _: inputs)

    def fake(args, **kwargs):
        if args[0].endswith("mindtct"):
            Path(args[-1] + ".xyt").write_text("not numeric\nnot numeric\n")
        return "bad output"

    monkeypatch.setattr(nbis, "run_checked", fake)
    with store.operation(config, "test"), pytest.raises(ResourceError, match="numeric"):
        nbis.verify(
            config, store, {"paths": {"bin": "/fake"}, "fingerprint": "a" * 64}, {}
        )


def test_changed_official_pin_rejects_readiness(monkeypatch):
    from fplink.resources import definitions

    record = {
        "recipe": nbis.RECIPE,
        "source_sha256": "0" * 64,
        "paths": {"bin": "/unused"},
    }
    assert definitions()["nbis"]["sha256"] != record["source_sha256"]
    with pytest.raises(ResourceError, match="definition changed"):
        nbis.check(record)
