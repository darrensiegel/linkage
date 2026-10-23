"""Phase 3 AC-012, AC-014, AC-015, AC-018..023: failure-aware enrollment."""

import json

import pytest

from fplink.artifacts import read_rows
from fplink.backends.base import ExtractionResult
from fplink.errors import ResourceError
from fplink.protocol.enrollment import ExtractionOverrides, extract_run
from fplink.protocol.export import load_export


def test_complete_and_resume(prepared):
    frozen = (prepared / "protocol.json").read_bytes()
    result = extract_run(prepared)
    assert result["successful"] and result["counts"]["test"]["a"]["successful"] == 5
    config, refs = load_export(prepared / "attack/nbis")
    assert len(refs["a"]) == len(refs["b"]) == 5
    assert config.threshold is None and config.calibration_status == "uncalibrated"
    with pytest.raises(ResourceError, match="already published"):
        extract_run(prepared)
    assert extract_run(prepared, ExtractionOverrides(resume=True))["action"] == "reused"
    assert (prepared / "protocol.json").read_bytes() == frozen
    refs["a"][0].path.write_text("corrupt")
    with pytest.raises(ResourceError, match="changed"):
        extract_run(prepared, ExtractionOverrides(resume=True))


def test_partial_does_not_relabel_cohort(prepared, mock_backend, monkeypatch):
    protocol = json.loads((prepared / "protocol.json").read_text())
    failed_hash = protocol["slots"][0]["capture"]["source_sha256"]
    original = mock_backend.extract

    def fail_one(sample, output):
        if sample.capture.source_sha256 == failed_hash:
            return ExtractionResult(
                status="failed",
                source_sha256=failed_hash,
                backend_fingerprint="a" * 64,
                error_code="injected failure",
            )
        return original(sample, output)

    monkeypatch.setattr(mock_backend, "extract", fail_one)
    truth = (prepared / "private/truth.jsonl").read_bytes()
    result = extract_run(prepared)
    assert not result["successful"] and result["status"] == "incomplete"
    assert (
        sum(c["failed"] for split in result["counts"].values() for c in split.values())
        == 1
    )
    rows = read_rows(
        next((prepared / "private/enrollment/nbis").glob("*/results.jsonl"))
    )
    assert len(rows) == 16 and sum(r["status"] == "success" for r in rows) == 15
    assert (prepared / "private/truth.jsonl").read_bytes() == truth
    assert not extract_run(prepared, ExtractionOverrides(resume=True))["successful"]


def test_source_change_retained_as_failed_slot(prepared, captures):
    protocol = json.loads((prepared / "protocol.json").read_text())
    relative = protocol["slots"][0]["capture"]["relative_path"]
    (captures / relative).write_text("changed")
    result = extract_run(prepared)
    assert result["status"] == "incomplete"
    assert (
        sum(c["failed"] for split in result["counts"].values() for c in split.values())
        == 1
    )


def test_interrupted_run_requires_new_run(prepared, monkeypatch):
    def interrupted(*args):
        raise OSError("disk failure")

    monkeypatch.setattr("fplink.protocol.export.export_records", interrupted)
    with pytest.raises(OSError):
        extract_run(prepared)
    assert not (prepared / "enrollment.nbis.json").exists()
    with pytest.raises(ResourceError, match="Interrupted"):
        extract_run(prepared)


def test_publication_race_rechecked_under_guard(prepared, monkeypatch):
    from contextlib import contextmanager

    from fplink import artifacts

    original = artifacts.guard
    interleaved = []

    @contextmanager
    def race(path):
        if path == prepared / ".enrollment.guard" and not interleaved:
            interleaved.append(True)
            assert extract_run(prepared)["successful"]
            interleaved.append((prepared / "enrollment.started.json").read_bytes())
        with original(path):
            yield

    monkeypatch.setattr(artifacts, "guard", race)
    with pytest.raises(ResourceError, match="already published"):
        extract_run(prepared)
    assert (prepared / "enrollment.started.json").read_bytes() == interleaved[1]
    assert extract_run(prepared, ExtractionOverrides(resume=True))["successful"]
