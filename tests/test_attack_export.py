"""Phase 3 AC-018, AC-019, AC-020: recursive boundary audit."""

import json

import pytest

from fplink.errors import ResourceError
from fplink.protocol.enrollment import extract_run
from fplink.protocol.export import load_export


def test_allowlist_and_no_private_population(prepared):
    extract_run(prepared)
    root = prepared / "attack/nbis"
    config, refs = load_export(root)
    protocol = json.loads((prepared / "protocol.json").read_text())
    calibration_ids = {
        s["record_id"] for s in protocol["slots"] if s["split"] == "calibration"
    }
    assert not calibration_ids & {r.record_id for side in refs.values() for r in side}
    for path in root.rglob("*"):
        assert not path.is_symlink()
        if path.is_file():
            assert path.stat().st_nlink == 1
            if path.suffix != ".xyt":
                text = path.read_text()
                assert "fvc2002" not in text and "source_sha256" not in text
                assert str(prepared) not in text and "subject_id" not in text
    assert config.intended == {"a": 5, "b": 5}
    (root / "private.json").write_text("{}")
    with pytest.raises(ResourceError, match="Unexpected"):
        load_export(root)


def test_malicious_metadata_and_links(prepared):
    extract_run(prepared)
    root = prepared / "attack/nbis"
    path = root / "a_records.jsonl"
    rows = [json.loads(line) for line in path.read_text().splitlines()]
    rows[0]["source_id"] = "101"
    path.write_text("\n".join(json.dumps(row) for row in rows))
    with pytest.raises(ResourceError):
        load_export(root)


@pytest.mark.parametrize("hidden", [".git", "__pycache__"])
def test_hidden_sidecars_rejected(prepared, hidden):
    extract_run(prepared)
    root = prepared / "attack/nbis"
    (root / hidden).mkdir()
    (root / hidden / "truth.json").write_text('{"subject_id": "private"}')
    with pytest.raises(ResourceError, match="Unexpected export directory"):
        load_export(root)
