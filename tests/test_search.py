"""Phase 4 AC-003, AC-010, AC-011, AC-012: hand-computed decisions."""

import pytest
from pydantic import ValidationError

from fplink.protocol.search import (
    DecisionPolicy,
    OrderedScores,
    apply_policy,
    summarize_search,
)


def test_ties_equality_zero_and_reject_all():
    scores = OrderedScores(
        probe_ids=["b0", "b1"], gallery_ids=["a2", "a1"], scores=[[9, 9], [0, 0]]
    )
    summaries = summarize_search(scores)
    assert summaries[0].best_a_record_id == "a1" and summaries[0].best_tie_count == 2
    assert summaries[0].runner_up_score == 9
    decisions = apply_policy(summaries, DecisionPolicy(kind="threshold", value=9))
    assert decisions[0].accepted and not decisions[1].accepted
    assert all(
        not p.accepted
        for p in apply_policy(summaries, DecisionPolicy(kind="reject_all"))
    )
    assert apply_policy(summaries, DecisionPolicy(kind="threshold", value=0))[
        1
    ].accepted


def test_unavailable_rows_and_singleton():
    scores = OrderedScores(probe_ids=["b"], gallery_ids=["a"], scores=[[None]])
    assert summarize_search(scores)[0].scoring_status == "failed"
    assert not apply_policy(
        summarize_search(scores), DecisionPolicy(kind="threshold", value=-1)
    )[0].accepted
    empty = OrderedScores(probe_ids=["b"], gallery_ids=[], scores=[[]])
    assert summarize_search(empty)[0].scoring_status == "empty_gallery"
    singleton = OrderedScores(probe_ids=["b"], gallery_ids=["a"], scores=[[4]])
    assert summarize_search(singleton)[0].runner_up_score is None


@pytest.mark.parametrize(
    "values",
    [
        dict(probe_ids=["b"], gallery_ids=["a"], scores=[]),
        dict(probe_ids=["b"], gallery_ids=["a", "a"], scores=[[1, 2]]),
        dict(probe_ids=["b"], gallery_ids=["a"], scores=[[-1]]),
    ],
)
def test_invalid_matrices(values):
    with pytest.raises(ValidationError):
        OrderedScores(**values)


def test_policy_requires_finite_explicit_value():
    for fields in [
        dict(kind="threshold"),
        dict(kind="threshold", value=float("inf")),
        dict(kind="reject_all", value=4),
    ]:
        with pytest.raises(ValidationError):
            DecisionPolicy.model_validate(fields)
