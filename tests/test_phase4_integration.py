"""Phase 4 AC-026: opt-in genuine complete NBIS/FVC experiment."""

import json
import os
from pathlib import Path

import pytest

from fplink.config import resolve_config
from fplink.experiment import run_experiment
from fplink.protocol.attack import load_attack
from fplink.protocol.enrollment import load_run
from fplink.protocol.linkage import load_link
from fplink.resource_io import atomic_json

pytestmark = pytest.mark.integration


def test_real_phase4_complete_run():
    work = os.environ.get("FPLINK_INTEGRATION_WORK_DIR")
    if not work:
        pytest.fail("Set FPLINK_INTEGRATION_WORK_DIR to genuine FVC/NBIS resources")
    config = resolve_config(
        overrides={
            "runtime": {
                "work_dir": work,
                "device": "cpu",
                "offline": os.environ.get("FPLINK_INTEGRATION_OFFLINE", "1") == "1",
            },
            "backends": ["nbis"],
        }
    )
    result = run_experiment(config)
    assert result["successful"], result
    run = Path(result["run_dir"])
    assert len(load_run(run)[1].slots) == 16
    package, refs = load_attack(Path(result["stages"]["calibration"]["attack_dir"]))
    assert len(refs["a"]) == len(refs["b"]) == 5
    _, link, predictions, matrix = load_link(
        Path(result["stages"]["link"]["output_dir"])
    )
    assert link.status == "complete" and len(predictions) == 5
    metrics = json.loads(
        (
            Path(result["stages"]["evaluation"]["evaluation_dir"]) / "metrics.json"
        ).read_text()
    )
    assert (
        metrics["counts"]["intended_known"] == 4
        and metrics["counts"]["intended_unknown"] == 1
    )
    assert metrics["calibration_support"]["usable_unknown"] == 1
    assert metrics["calibration_support"]["unknown_resolution"] == 1
    assert sum(
        metrics["conditional"][name]["value"]
        for name in [
            "known_correct_acceptance",
            "known_wrong_acceptance",
            "known_rejection",
        ]
    ) == pytest.approx(1)
    report = Path(result["stages"]["report"]["report_dir"])
    assert (report / "report.md").is_file() and len(
        list((report / "plots").glob("*.png"))
    ) == 2
    atomic_json(config.runtime.work_dir / "phase4-evidence.json", result)
