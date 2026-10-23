"""Phase 3 AC-025: opt-in genuine enrollment and BOZORTH3 cell parity."""

import csv
import json
import os
from pathlib import Path
from uuid import uuid4

import pytest

from fplink.artifacts import read_rows
from fplink.backends.nbis import NbisBackend
from fplink.config import resolve_config
from fplink.protocol.enrollment import ExtractionOverrides, extract_run, prepare_run
from fplink.protocol.export import load_export
from fplink.resource_io import atomic_json, run_checked
from fplink.resources import ResourceStore

pytestmark = pytest.mark.integration


def test_real_phase3_enrollment_and_scores():
    workspace = os.environ.get("FPLINK_INTEGRATION_WORK_DIR")
    if not workspace:
        pytest.fail(
            "Set FPLINK_INTEGRATION_WORK_DIR to prepared genuine FVC/NBIS resources"
        )
    config = resolve_config(
        overrides={
            "runtime": {
                "work_dir": workspace,
                "offline": os.environ.get("FPLINK_INTEGRATION_OFFLINE", "1") == "1",
                "device": "cpu",
            },
            "backends": ["nbis"],
        }
    )
    prepared = prepare_run(config)
    run = Path(prepared["run_dir"])
    result = extract_run(run)
    assert result["status"] in {"complete", "incomplete"}
    rows = read_rows(next((run / "private/enrollment/nbis").glob("*/results.jsonl")))
    assert len(rows) == 16
    assert sum(r["split"] == "calibration" for r in rows) == 6
    assert sum(r["split"] == "test" for r in rows) == 10
    score_config, refs = load_export(run / "attack/nbis")
    assert score_config.threshold is None
    assert len(refs["a"]) >= 2 and len(refs["b"]) >= 2
    truth = {row["record_id"]: row for row in read_rows(run / "private/truth.jsonl")}
    assert any(
        truth[a.record_id]["finger_id"] == truth[b.record_id]["finger_id"]
        for a in refs["a"]
        for b in refs["b"]
    )
    assert any(
        truth[a.record_id]["finger_id"] != truth[b.record_id]["finger_id"]
        for a in refs["a"]
        for b in refs["b"]
    )
    record = ResourceStore(config.runtime.work_dir).cached("nbis")
    assert record is not None
    backend = NbisBackend(Path(record["paths"]["bin"]))
    output = config.runtime.work_dir / "phase3-scores" / uuid4().hex / "scores.csv"
    scored = backend.score_matrix(refs["b"], refs["a"], output, workers=2)
    assert scored.status == "complete"
    with output.open(newline="") as stream:
        scores = list(csv.DictReader(stream))
    for row, (b, a) in zip(
        scores, ((b, a) for b in refs["b"] for a in refs["a"]), strict=True
    ):
        assert row["probe_id"] == b.record_id and row["gallery_id"] == a.record_id
        assert int(row["score"]) == int(
            run_checked(
                [str(backend.bin_dir / "bozorth3"), str(b.path), str(a.path)],
                timeout=120,
            )
        )
    before = (run / "private/truth.jsonl").read_bytes()
    reopened = extract_run(run, ExtractionOverrides(resume=True))
    assert reopened["action"] == "reused"
    assert (run / "private/truth.jsonl").read_bytes() == before
    atomic_json(
        config.runtime.work_dir / "phase3-evidence.json",
        {
            "schema_version": 1,
            "run_dir": str(run),
            "result": result,
            "scores": scored.model_dump(mode="json"),
            "score_path": str(output),
            "backend_bin": str(backend.bin_dir),
            "protocol": json.loads((run / "protocol.json").read_text())["counts"],
        },
    )
