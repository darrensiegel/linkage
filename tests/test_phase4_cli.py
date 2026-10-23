"""Phase 4 AC-020..025, AC-027: documented stage controls and orchestration."""

import json
from pathlib import Path

import pytest
from typer.testing import CliRunner

from fplink.cli import app
from fplink.experiment import RunOptions, run_experiment

runner = CliRunner()


def test_complete_workflow_and_raw_independent_resume(
    phase3_config, mock_backend, monkeypatch, captures
):
    import shutil

    monkeypatch.setattr(
        "fplink.protocol.enrollment.backend_for",
        lambda config: (mock_backend, {"paths": {"bin": str(mock_backend.bin_dir)}}),
    )
    monkeypatch.setattr("fplink.backends.scoring.run_checked", lambda *a, **k: "42")
    result = run_experiment(phase3_config)
    assert result["successful"] and set(result["stages"]) == {
        "prepare",
        "enrollment",
        "calibration",
        "link",
        "evaluation",
        "report",
    }
    run = Path(result["run_dir"])
    shutil.rmtree(captures)
    config = phase3_config.model_copy(deep=True)
    config.runtime.resume = True
    reopened = run_experiment(config, RunOptions(run_dir=run))
    assert reopened["action"] == "reused"
    from fplink.errors import ResourceError
    from fplink.resource_io import atomic_json, fingerprint

    workflow = json.loads((run / "workflow.json").read_text())
    changed = dict(workflow)
    changed["receipts"] = {**workflow["receipts"], "link": "wrong"}
    changed["identity"] = fingerprint(
        {k: v for k, v in changed.items() if k != "identity"}
    )
    atomic_json(run / "workflow.json", changed)
    with pytest.raises(ResourceError, match="linkage binding"):
        run_experiment(config, RunOptions(run_dir=run))
    atomic_json(run / "workflow.json", workflow)
    config.calibration.target_fpir = 0.5
    with pytest.raises(Exception, match="settings changed"):
        run_experiment(config, RunOptions(run_dir=run))


@pytest.mark.parametrize(
    "args",
    [
        ["run", "--dataset", "nist-sd302"],
        ["run", "--device", "mps"],
        ["run", "--resume"],
        ["calibrate", "--run-dir", "missing", "--backend", "all"],
    ],
)
def test_unsupported_or_invalid_before_mutation(args, tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    result = runner.invoke(app, args)
    assert result.exit_code == 2, result.output
    assert list(tmp_path.iterdir()) == []


def test_calibration_cli_precedence(prepared, mock_backend, monkeypatch, tmp_path):
    from fplink.protocol.enrollment import extract_run

    extract_run(prepared)
    monkeypatch.setattr("fplink.backends.scoring.run_checked", lambda *a, **k: "42")
    config = tmp_path / "override.yaml"
    config.write_text(
        "calibration: {method: fixed, fixed_threshold: 50}\nruntime: {offline: true, workers: 2}\n"
    )
    result = runner.invoke(
        app,
        [
            "calibrate",
            "--run-dir",
            str(prepared),
            "--config",
            str(config),
            "--fixed-threshold",
            "100",
            "--no-offline",
        ],
    )
    assert result.exit_code == 0, result.output
    analysis = Path(json.loads(result.stdout)["analysis_dir"])
    request = json.loads((analysis / "request.json").read_text())
    assert request["runtime"]["offline"] is False and request["runtime"]["workers"] == 2
    assert request["scientific"]["settings"]["fixed_threshold"] == 100


@pytest.mark.parametrize(
    "runtime",
    ["{workers: 0}", "{workers: true}", "{offline: 'false'}", "[]", "{surprise: true}"],
)
def test_invalid_calibration_runtime_before_publication(prepared, tmp_path, runtime):
    from fplink.errors import ConfigError
    from fplink.protocol.calibration import CalibrationOptions, calibration_settings

    config = tmp_path / "invalid.yaml"
    config.write_text(f"runtime: {runtime}\n")
    with pytest.raises(ConfigError):
        calibration_settings(prepared, CalibrationOptions(config=config))
    assert not (prepared / "experiments").exists()


def test_blocked_workflow_readback(phase3_config, mock_backend, monkeypatch):
    monkeypatch.setattr(
        "fplink.protocol.enrollment.backend_for",
        lambda config: (mock_backend, {"paths": {"bin": str(mock_backend.bin_dir)}}),
    )
    monkeypatch.setattr(
        "fplink.backends.scoring.run_checked", lambda *a, **k: "invalid"
    )
    result = run_experiment(phase3_config)
    assert result["status"] == "blocked"
    config = phase3_config.model_copy(deep=True)
    config.runtime.resume = True
    reopened = run_experiment(config, RunOptions(run_dir=Path(result["run_dir"])))
    assert reopened["status"] == "blocked" and not reopened["successful"]


@pytest.mark.parametrize("document", ["[]", "false", "0"])
def test_nonmapping_calibration_config_rejected(prepared, tmp_path, document):
    from fplink.errors import ConfigError
    from fplink.protocol.calibration import CalibrationOptions, calibration_settings

    path = tmp_path / "invalid.yaml"
    path.write_text(document)
    with pytest.raises(ConfigError, match="mapping"):
        calibration_settings(prepared, CalibrationOptions(config=path))
