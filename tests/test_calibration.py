"""Phase 4 AC-001..005: independently calculated search calibration."""

from fplink.config import CalibrationConfig
from fplink.protocol.calibration import CalibrationInput, fit_threshold
from fplink.protocol.search import OrderedScores


def data(scores=None):
    return CalibrationInput(
        scores=OrderedScores(
            probe_ids=["known", "unknown"],
            gallery_ids=["mate", "other"],
            scores=scores or [[10, 2], [9, 8]],
        ),
        mates={"known": "mate", "unknown": None},
        intended_known=1,
        intended_unknown=1,
        backend_fingerprint="a" * 64,
    )


def test_gallery_max_threshold_and_resolution():
    decision = fit_threshold(data(), CalibrationConfig())
    assert decision.policy is not None
    assert decision.policy.kind == "threshold" and decision.policy.value == 10
    assert decision.support["correct_known_accepted"] == 1
    assert decision.support["unknown_accepted"] == 0
    assert decision.support["unknown_resolution"] == 1
    assert len(decision.candidates) == 3


def test_reject_all_is_valid_but_missing_support_is_blocked():
    rejected = fit_threshold(data([[8, 2], [10, 9]]), CalibrationConfig())
    assert rejected.policy is not None
    assert rejected.policy.kind == "reject_all"
    missing = data()
    missing.mates = {"known": "mate", "unknown": "other"}
    blocked = fit_threshold(missing, CalibrationConfig())
    assert blocked.status == "blocked" and blocked.policy is None
    corrupted = data([[10, None], [2, 1]])
    assert fit_threshold(corrupted, CalibrationConfig()).status == "blocked"


def test_fixed_origin_and_private_fit_inputs():
    fixed = fit_threshold(data(), CalibrationConfig(method="fixed", fixed_threshold=-1))
    assert fixed.policy is not None
    assert fixed.method == "fixed" and fixed.policy.value == -1
    assert fixed.support["achieved_fpir"] == 1
    original = data()
    baseline = fit_threshold(original, CalibrationConfig())
    # No unrestricted context/test scores/truth exist in the fitting DTO.
    assert set(CalibrationInput.model_fields) == {
        "scores",
        "mates",
        "intended_known",
        "intended_unknown",
        "backend_fingerprint",
        "complete",
    }
    assert (
        fit_threshold(original.model_copy(deep=True), CalibrationConfig()) == baseline
    )


def test_pairwise_fmr_cannot_substitute_for_search_fpir():
    # 1/4 impostor pairs accepts at threshold 9, but 1/1 unknown searches accepts.
    d = data([[10, 0], [9, 0]])
    fitted = fit_threshold(d, CalibrationConfig(target_fpir=0.3))
    assert fitted.policy is not None
    assert fitted.policy.value == 10 and fitted.support["achieved_fpir"] == 0


def test_wrapper_seals_before_test_read_and_needs_no_raw(
    prepared, captures, monkeypatch
):
    import shutil
    from pathlib import Path

    from fplink.protocol import attack
    from fplink.protocol.calibration import CalibrationOptions, calibrate_run
    from fplink.protocol.enrollment import extract_run
    from fplink.protocol.stages import load_stage

    extract_run(prepared)
    shutil.rmtree(captures)
    monkeypatch.setattr("fplink.backends.scoring.run_checked", lambda *a, **k: "7")
    original = attack.finalize_attack
    checked = []

    def finalize(source, decision, output):
        load_stage(output.parent.parent / "calibration", "calibration")
        checked.append(True)
        return original(source, decision, output)

    monkeypatch.setattr(attack, "finalize_attack", finalize)
    result = calibrate_run(prepared)
    assert checked and result["successful"]
    reopened = calibrate_run(
        prepared,
        CalibrationOptions(analysis_dir=Path(result["analysis_dir"]), resume=True),
    )
    assert reopened["action"] == "reused"


def test_fixed_failure_preserves_policy_but_marks_incomplete():
    decision = fit_threshold(
        data([[10, None], [9, 8]]),
        CalibrationConfig(method="fixed", fixed_threshold=10),
    )
    assert decision.policy is not None
    assert decision.status == "incomplete"
    assert decision.support["coverage_complete"] is False
