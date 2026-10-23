"""Phase 2 AC-018..020: resource commands, partial behavior, and read-only checks."""

import json

import pytest
from typer.testing import CliRunner

from fplink.cli import app
from fplink.config import resolve_config
from fplink.resources import ResourceResult, inspect_backends, summarize

runner = CliRunner()


@pytest.mark.parametrize("args", [["bootstrap"], ["doctor"], ["datasets", "fetch"]])
def test_help_readonly(tmp_path, monkeypatch, args):
    monkeypatch.chdir(tmp_path)
    assert runner.invoke(app, [*args, "--help"]).exit_code == 0
    assert not list(tmp_path.iterdir())


def test_doctor_missing_workspace_readonly(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    result = runner.invoke(app, ["doctor"])
    assert result.exit_code == 1, result.output
    data = json.loads(result.stdout)
    assert {item["resource"] for item in data["outcomes"]} == {"nbis", "deepprint"}
    assert all(item["state"] == "missing" for item in data["outcomes"])
    assert not list(tmp_path.iterdir())


@pytest.mark.parametrize("partial", [True, False])
def test_bootstrap_partial_exit_and_cli_precedence(tmp_path, monkeypatch, partial):
    config = tmp_path / "config.yaml"
    config.write_text(
        "backends: [nbis, deepprint]\nruntime: {offline: true, allow_partial: true}"
    )

    def mocked(config):
        assert config.runtime.offline is False
        assert config.runtime.allow_partial == partial
        return summarize(
            [
                ResourceResult(resource="nbis", state="installed"),
                ResourceResult(resource="deepprint", state="blocked"),
            ],
            allow_partial=partial,
        )

    monkeypatch.setattr("fplink.resources.bootstrap", mocked)
    result = runner.invoke(
        app,
        [
            "bootstrap",
            "--config",
            str(config),
            "--no-offline",
            "--allow-partial" if partial else "--no-allow-partial",
        ],
    )
    assert result.exit_code == (0 if partial else 1), result.output
    assert json.loads(result.stdout)["status"] == "partial"


def test_doctor_does_not_require_unrelated_nist_input(tmp_path):
    config = tmp_path / "nist.yaml"
    config.write_text(
        "dataset: {name: nist-sd302, root: /not/available}\nruntime: {work_dir: /missing/work}"
    )
    result = runner.invoke(app, ["doctor", "--config", str(config)])
    assert result.exit_code == 1, result.output
    assert json.loads(result.stdout)["status"] == "failed"


def test_local_inputs_and_readiness_no_mutation(tmp_path, monkeypatch):
    bins = tmp_path / "bin"
    bins.mkdir()
    for name in ("mindtct", "bozorth3", "cjpegl"):
        (bins / name).write_text("executable mock")
    monkeypatch.setattr(
        "fplink.backends.nbis.run_checked", lambda *a, **k: "NBIS 5.0.0"
    )
    config = resolve_config(
        overrides={
            "runtime": {"work_dir": tmp_path / "work"},
            "resources": {"nbis_bin_dir": bins},
            "backends": ["nbis"],
        }
    )
    result = inspect_backends(config)
    assert result.successful
    assert not (tmp_path / "work").exists()


def test_nist_fetch_rejected_without_mutation(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    result = runner.invoke(
        app,
        ["datasets", "fetch", "--dataset", "nist-sd302", "--nist-root", str(tmp_path)],
    )
    assert result.exit_code == 1
    assert "obtained separately" in result.output
    assert not list(tmp_path.iterdir())


def test_all_backend_continuation_after_bad_native_output(tmp_path, monkeypatch):
    from fplink.backends import deepprint, nbis
    from fplink.errors import ResourceError
    from fplink.resources import ResourceStore, bootstrap

    config = resolve_config(
        overrides={
            "runtime": {"work_dir": tmp_path / "work"},
            "backends": ["nbis", "deepprint"],
            "resources": {"verify_sample": True},
        }
    )

    def record(name):
        return {
            "resource": name,
            "paths": {},
            "fingerprint": "a" * 64,
            "external": False,
        }

    monkeypatch.setattr(nbis, "prepare", lambda *args: record("nbis"))
    monkeypatch.setattr(deepprint, "prepare", lambda *args: record("deepprint"))
    monkeypatch.setattr("fplink.datasets.fvc.fetch", lambda *args: {})

    def failed(*args):
        raise ResourceError("Invalid NBIS .xyt numeric output")

    monkeypatch.setattr(nbis, "verify", failed)
    visited = []
    monkeypatch.setattr(
        deepprint, "verify", lambda *args: visited.append("deepprint") or {}
    )
    monkeypatch.setattr(
        ResourceStore, "save", lambda self, name, paths, **kwargs: record(name)
    )
    result = bootstrap(config)
    assert visited == ["deepprint"]
    assert result.status == "partial" and not result.successful
    assert [item.state for item in result.outcomes] == ["invalid", "sample_verified"]


def test_doctor_requested_sample_depth_uses_only_existing_evidence(
    tmp_path, monkeypatch
):
    bins = tmp_path / "bin"
    bins.mkdir()
    for name in ("mindtct", "bozorth3", "cjpegl"):
        (bins / name).write_text("mock")
    monkeypatch.setattr("fplink.backends.nbis.run_checked", lambda *a, **k: "version")
    config = resolve_config(
        overrides={
            "runtime": {"work_dir": tmp_path / "work"},
            "resources": {"nbis_bin_dir": bins, "verify_sample": True},
            "backends": ["nbis"],
        }
    )
    result = inspect_backends(config)
    assert result.outcomes[0].state == "installed" and not result.successful
    assert not config.runtime.work_dir.exists()
