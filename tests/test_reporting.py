"""Phase 4 AC-017..019: actual headless artifacts and aggregate privacy."""

import json
from pathlib import Path

from PIL import Image

from fplink.protocol.evaluation import evaluate_run
from fplink.reporting import report_run


def test_report_plots_and_private_boundary(prepared, phase4_analysis, phase4_linked):
    evaluation = evaluate_run(prepared, phase4_linked, phase4_analysis)
    result = report_run(
        prepared, phase4_analysis, evaluation_dir=Path(evaluation["evaluation_dir"])
    )
    assert result["successful"]
    report = Path(result["report_dir"])
    text = (report / "report.md").read_text()
    assert (
        "100 percentage points" in text
        and "descriptive only, not threshold selection" in text
    )
    assert "undefined" in text and "reject_all" in text
    assert (
        str(prepared) not in text
        and "subject_id" not in text
        and "source_sha256" not in text
    )
    assert text.index("Results and coverage") < text.index("Performance and runtime")
    for path in (report / "plots").glob("*.png"):
        with Image.open(path) as image:
            image.verify()
        assert path.stat().st_size > 1000
    assert len(list((report / "plots").glob("*.png"))) == 2
    assert (
        report_run(
            prepared,
            phase4_analysis,
            evaluation_dir=Path(evaluation["evaluation_dir"]),
            resume=True,
        )["action"]
        == "reused"
    )
    assert (
        json.loads((report / "metrics.json").read_text())["counts"]["intended_known"]
        == 4
    )
