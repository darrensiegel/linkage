"""Phase 3 AC-001, AC-011, AC-023, AC-024: operational CLI contracts."""

import json
from pathlib import Path

import pytest
from typer.testing import CliRunner

from fplink.cli import app
from fplink.errors import ConfigError

runner = CliRunner()


def test_inspect_prepare_extract_cli(phase3_config, prepared):
    from fplink.config import serialize_config

    path = prepared.parent.parent / "cli.yaml"
    path.write_text(serialize_config(phase3_config))
    result = runner.invoke(app, ["datasets", "inspect", "--config", str(path)])
    assert result.exit_code == 0, result.output
    assert json.loads(result.stdout)["captures"] == 80
    result = runner.invoke(app, ["prepare", "--config", str(path), "--seed", "734"])
    assert result.exit_code == 0, result.output
    run = Path(json.loads(result.stdout)["run_dir"])
    assert json.loads((run / "protocol.json").read_text())["seed"] == 734
    result = runner.invoke(
        app, ["extract", "--run-dir", str(run), "--no-offline", "--workers", "2"]
    )
    assert result.exit_code == 0, result.output
    request = json.loads(
        next((run / "private/enrollment/nbis").glob("*/request.json")).read_text()
    )
    assert request["runtime"]["offline"] is False and request["runtime"]["workers"] == 2


@pytest.mark.parametrize(
    "args",
    [
        ["prepare", "--device", "mps"],
        ["prepare", "--device", "cuda"],
        ["datasets", "inspect", "--dataset", "nist-sd302"],
        ["extract", "--backend", "all", "--run-dir", "missing"],
    ],
)
def test_unsupported_before_mutation(args, tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    result = runner.invoke(app, args)
    assert result.exit_code == 2, result.output
    assert list(tmp_path.iterdir()) == []


def test_phase_specific_safety_controls(phase3_config):
    from fplink.datasets.preparation import validate_phase

    phase3_config.protocol.forbid_duplicate_hashes = False
    with pytest.raises(ConfigError):
        validate_phase(phase3_config)
