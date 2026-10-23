"""AC-004 through AC-006, AC-008, AC-009, AC-014, AC-015, AC-017."""

import subprocess
import sys
from importlib.metadata import version
from pathlib import Path

import pytest
import yaml
from typer.testing import CliRunner

from fplink.cli import app
from fplink.config import resolve_config

runner = CliRunner()


@pytest.mark.parametrize("command", ["run", "calibrate", "link", "evaluate", "report"])
def test_stage_help_is_readonly(command, tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    result = runner.invoke(app, [command, "--help"])
    assert result.exit_code == 0 and list(tmp_path.iterdir()) == []


def test_config_validate_and_false(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    path = tmp_path / "config.yaml"
    path.write_text("runtime: {workers: 2, offline: true}")
    result = runner.invoke(
        app,
        [
            "config",
            "validate",
            "--config",
            str(path),
            "--no-offline",
            "--backend",
            "all",
        ],
    )
    assert result.exit_code == 0, result.output
    data = yaml.safe_load(result.stdout)
    assert data["runtime"]["offline"] is False
    assert data["runtime"]["workers"] == 2
    assert data["backends"] == ["nbis", "deepprint"]
    assert list(tmp_path.iterdir()) == [path]


def test_workspace_cli_and_conflict(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    first = runner.invoke(app, ["workspace", "init"])
    assert first.exit_code == 0, first.output
    path = tmp_path / "work" / "config.resolved.yaml"
    assert resolve_config(path).protocol.seed == 733
    assert "Unchanged" in runner.invoke(app, ["workspace", "init"]).stdout
    conflict = runner.invoke(app, ["workspace", "init", "--seed", "734"])
    assert conflict.exit_code == 1
    assert "choose another workspace" in conflict.stderr
    assert resolve_config(path).protocol.seed == 733


@pytest.mark.parametrize(
    "args",
    [
        ["workspace", "init", "--workers", "0"],
        ["run", "--device", "magic"],
        ["run", "--dataset", "nist-sd302"],
        ["extract"],
        ["evaluate", "--run-dir", "run"],
        ["run", "--unexpected"],
        ["workspace", "init", "--dataset-root", "a", "--nist-root", "b"],
    ],
)
def test_invalid_inputs_no_writes(args, tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    result = runner.invoke(app, args)
    assert result.exit_code == 2, result.output
    assert list(tmp_path.iterdir()) == []


def test_nist_root_override(tmp_path):
    config = tmp_path / "nist.yaml"
    config.write_text("dataset: {name: nist-sd302, root: /missing}")
    result = runner.invoke(
        app,
        ["config", "validate", "--config", str(config), "--nist-root", str(tmp_path)],
    )
    assert result.exit_code == 0, result.output
    assert yaml.safe_load(result.stdout)["protocol"]["mode"] == "main"


def test_installed_console_subprocess(tmp_path):
    executable = str(Path(sys.executable).parent / "fplink")
    for args in (["--help"], ["--version"], ["config", "validate"]):
        result = subprocess.run(
            [executable, *args],
            cwd=tmp_path,
            capture_output=True,
            text=True,
            check=False,
        )
        assert result.returncode == 0, result.stderr
        if args == ["--version"]:
            assert result.stdout.strip() == version("fplink")
    result = subprocess.run(
        [executable, "link", "--attack-dir", "attack", "--output", "out"],
        cwd=tmp_path,
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 1
    assert list(tmp_path.iterdir()) == []


def test_backend_home_path_expansion(tmp_path, monkeypatch):
    tools = tmp_path / "tools"
    tools.mkdir()
    monkeypatch.setenv("HOME", str(tmp_path))
    result = runner.invoke(app, ["doctor", "--nbis-bin-dir", "~/tools"])
    assert result.exit_code == 1, result.output
    assert "Missing NBIS" in result.output


@pytest.mark.parametrize(
    "section", ["runtime: []", "dataset: null", "protocol: 7", "resources: false"]
)
@pytest.mark.parametrize("command", [["config", "validate"], ["workspace", "init"]])
def test_absent_cli_flags_do_not_hide_invalid_yaml(
    tmp_path, monkeypatch, section, command
):
    monkeypatch.chdir(tmp_path)
    path = tmp_path / "invalid.yaml"
    path.write_text(section)
    result = runner.invoke(app, [*command, "--config", str(path)])
    assert result.exit_code == 2, result.output
    assert list(tmp_path.iterdir()) == [path]
