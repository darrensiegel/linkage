"""Phase 4 AC-013..016, AC-018: independent counts and original truth."""

import json
import shutil

import pytest

from fplink.errors import ResourceError
from fplink.protocol.evaluation import evaluate_predictions, evaluate_run
from fplink.protocol.search import (
    DecisionPolicy,
    OrderedScores,
    apply_policy,
    summarize_search,
)


def truth():
    return [
        dict(record_id=f"a{i}", finger_id=f"f{i}", side="a") for i in range(1, 5)
    ] + [
        dict(record_id="k1", finger_id="f1", side="b", membership="overlap"),
        dict(record_id="k2", finger_id="f2", side="b", membership="overlap"),
        dict(record_id="k3", finger_id="f4", side="b", membership="overlap"),
        dict(record_id="u", finger_id="f9", side="b", membership="b_only"),
    ]


def test_independent_counts_and_denominators():
    matrix = OrderedScores(
        probe_ids=["k1", "k2", "u"],
        gallery_ids=["a1", "a2", "a3"],
        scores=[[90, 20, 10], [95, 90, 0], [10, 20, 30]],
    )
    policy = DecisionPolicy(kind="threshold", value=50)
    metrics, outcomes = evaluate_predictions(
        truth(), matrix, apply_policy(summarize_search(matrix), policy), policy
    )
    assert metrics["conditional"]["known_correct_acceptance"]["value"] == 0.5
    assert metrics["conditional"]["known_wrong_acceptance"]["value"] == 0.5
    assert metrics["conditional"]["accepted_link_precision"]["value"] == 0.5
    assert metrics["original_cohort"]["known_correct_acceptance"]["denominator"] == 3
    assert metrics["counts"]["known_unscorable"] == 1
    assert metrics["conditional"]["rank1"]["value"] == 0.5
    assert (
        metrics["pairwise"]["fmr"]["numerator"] == 1
        and metrics["pairwise"]["fmr"]["denominator"] == 7
    )
    assert metrics["conditional"]["unknown_fpir"]["value"] == 0
    assert next(r for r in outcomes if r["b_record_id"] == "k3")[
        "mate_enrollment_failed"
    ]


def test_failed_mate_stays_known_and_nulls_are_explicit():
    matrix = OrderedScores(probe_ids=["k3"], gallery_ids=["a1"], scores=[[95]])
    policy = DecisionPolicy(kind="threshold", value=50)
    metrics, outcomes = evaluate_predictions(
        truth(), matrix, apply_policy(summarize_search(matrix), policy), policy
    )
    assert (
        metrics["counts"]["known_wrong"] == 1
        and metrics["counts"]["unknown_wrong"] == 0
    )
    assert outcomes[2]["true_rank"] is None
    rejected = DecisionPolicy(kind="reject_all")
    no_accept, _ = evaluate_predictions(
        truth(), matrix, apply_policy(summarize_search(matrix), rejected), rejected
    )
    assert no_accept["conditional"]["accepted_link_precision"]["value"] is None
    assert no_accept["conditional"]["rank1"]["undefined_reason"]


def test_bound_evaluation_without_raw_and_sweep_invariance(
    prepared, captures, phase4_analysis, phase4_linked
):
    shutil.rmtree(captures)
    policy = (phase4_analysis / "calibration/decision.json").read_bytes()
    result = evaluate_run(prepared, phase4_linked, phase4_analysis)
    assert result["successful"]
    from pathlib import Path

    evaluation = Path(result["evaluation_dir"])
    metrics = json.loads((evaluation / "metrics.json").read_text())
    assert (
        metrics["counts"]["intended_known"] == 4
        and metrics["counts"]["intended_unknown"] == 1
    )
    assert metrics["conditional"]["known_rejection"]["value"] == 1
    assert metrics["conditional"]["accepted_link_precision"]["value"] is None
    assert "descriptive only" in (evaluation / "descriptive_sweep.json").read_text()
    assert (phase4_analysis / "calibration/decision.json").read_bytes() == policy
    assert (
        evaluate_run(prepared, phase4_linked, phase4_analysis, resume=True)["action"]
        == "reused"
    )
    with (phase4_linked / "predictions.csv").open("a") as stream:
        stream.write("foreign\n")
    with pytest.raises(ResourceError):
        evaluate_run(prepared, phase4_linked, phase4_analysis)
