"""Phase 3 AC-009, AC-010, AC-011, AC-022: frozen run publication."""

import json

import pytest

from fplink.artifacts import read_rows
from fplink.errors import ResourceError
from fplink.protocol.enrollment import load_run, prepare_run


def test_prepared_run_snapshot_and_truth(phase3_config):
    from pathlib import Path

    result = prepare_run(phase3_config)
    root = Path(result["run_dir"])
    manifest, protocol = load_run(root)
    assert manifest.kind == "prepared" and len(protocol.slots) == 16
    intent = read_rows(root / "private/enrollment_manifest.jsonl")
    truth = read_rows(root / "private/truth.jsonl")
    assert {r["record_id"] for r in intent} == {r["record_id"] for r in truth}
    assert all(r["subject_id"] is None for r in truth)
    assert not (root / "attack").exists()
    assert not (phase3_config.runtime.work_dir / "config.resolved.yaml").exists()
    (root / "protocol.json").write_text(json.dumps({}))
    with pytest.raises(ResourceError, match="changed"):
        load_run(root)


def test_failed_preparation_preserves_diagnostics(phase3_config, captures):
    for path in captures.glob("110_*.tif"):
        path.unlink()
    with pytest.raises(ResourceError, match="diagnostic inventory"):
        prepare_run(phase3_config)
    assert list((phase3_config.runtime.work_dir / "cache/inventory").iterdir())
    assert not (phase3_config.runtime.work_dir / "runs").exists()
