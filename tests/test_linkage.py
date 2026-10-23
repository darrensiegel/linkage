"""Phase 4 AC-009..012: package-only linkage, failures and immutable results."""

import shutil

import pytest

from fplink.errors import ResourceError
from fplink.protocol.linkage import LinkRuntime, link_package, load_link


def test_standalone_ties_readback_and_no_raw(
    ready, prepared, captures, mock_backend, monkeypatch, tmp_path
):
    shutil.rmtree(prepared)
    shutil.rmtree(captures)
    monkeypatch.setattr("fplink.backends.scoring.run_checked", lambda *a, **k: "42")
    output = tmp_path / "result"
    runtime = LinkRuntime(nbis_bin_dir=mock_backend.bin_dir)
    assert link_package(ready, output, runtime)["successful"]
    _, summary, predictions, matrix = load_link(output)
    assert summary.tie_probes == 5 and len(predictions) == 5
    assert len({p.predicted_a_record_id for p in predictions}) == 1
    assert all(p.accepted and p.runner_up_score == 42 for p in predictions)
    assert (
        link_package(ready, output, runtime.model_copy(update={"resume": True}))[
            "action"
        ]
        == "reused"
    )
    with pytest.raises(ResourceError):
        link_package(ready, output, runtime)


def test_pair_failure_never_accepts_partial_max(
    ready, mock_backend, monkeypatch, tmp_path
):
    def fail(command, **kwargs):
        raise ResourceError("timeout")

    monkeypatch.setattr("fplink.backends.scoring.run_checked", fail)
    output = tmp_path / "failed"
    assert not link_package(
        ready, output, LinkRuntime(nbis_bin_dir=mock_backend.bin_dir)
    )["successful"]
    _, _, predictions, _ = load_link(output)
    assert all(
        not p.accepted and p.best_score is None and p.scoring_status == "failed"
        for p in predictions
    )
