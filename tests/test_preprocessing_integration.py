"""AC-001 AC-002 AC-004 AC-006 AC-008 AC-009 AC-010: retained genuine study evidence.

Read-only verification never reopens or rescores the final population.
"""

import os
from pathlib import Path

import pytest

from fplink.artifacts import read_json
from fplink.protocol.calibration import load_decision
from fplink.protocol.enrollment import load_run
from fplink.protocol.linkage import load_link
from fplink.protocol.stages import load_stage
from fplink.research_study import check_population

pytestmark = pytest.mark.integration


def test_retained_preprocessing_study():
    if not os.environ.get("FPLINK_PREPROCESSING_STUDY_DIR"):
        pytest.skip(
            "Supply FPLINK_PREPROCESSING_STUDY_DIR with completed private study artifacts"
        )
    root = Path(os.environ["FPLINK_PREPROCESSING_STUDY_DIR"])
    result = read_json(root / "final-result.json")
    run = Path(result["run_dir"])
    _, protocol = load_run(run)
    declaration = read_json(root / "declaration.json")
    selection = read_json(root / "selection.json")
    check_population(protocol, declaration, selection["selected_recipe"], selection)
    pre = load_stage(root / "preliminary-calibration", "study-precalibration")
    before = load_decision(root / "preliminary-calibration/decision.json")
    after = load_decision(
        Path(result["calibration"]["analysis_dir"]) / "calibration/decision.json"
    )
    assert before.identity == after.identity == pre.inputs["decision"]
    assert result["decision_replayed_exactly"] and result["successful"]
    assert Path(pre.inputs["study_guard"]).is_file()
    parity = read_json(root / "upstream-parity/parity.json")
    assert all(i["tensor_exact"] for i in parity["inputs"])
    assert max(parity["worker_vs_complete_upstream_max_differences"]) < 1e-6
    verified = read_json(root / "verification.json")
    assert (
        verified["baseline_artifacts_unchanged"]
        and verified["legacy_code_and_environment_unchanged"]
    )
    assert verified["guard_precedes_final_encoding"]
    _, _, original, matrix = load_link(Path(result["link"]["output_dir"]))
    _, _, isolated, isolated_matrix = load_link(root / "isolation/output/final")
    assert original == isolated and matrix == isolated_matrix
    assert (
        len(matrix.gallery_ids)
        == protocol.counts["test"]["a"]
        == protocol.counts["calibration"]["a"]
    )
