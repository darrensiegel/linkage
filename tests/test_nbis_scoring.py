"""Phase 3 AC-016, AC-017, AC-019: scores and explicit matrix failures."""

import csv
import shutil

import pytest

from fplink.backends.base import TemplateRef
from fplink.errors import ResourceError
from fplink.protocol.enrollment import extract_run
from fplink.protocol.export import load_export
from fplink.resource_io import digest


def test_order_zero_failure_and_empty(tmp_path, mock_backend, monkeypatch):
    paths = []
    for index in range(3):
        path = tmp_path / f"{index}.xyt"
        path.write_text(f"{index} 2 3 4\n2 3 4 5\n")
        paths.append(
            TemplateRef(
                record_id=f"{index:032x}",
                path=path,
                sha256=digest(path),
                compatibility_fingerprint="a" * 64,
            )
        )

    def score(command, **kwargs):
        assert kwargs["timeout"] == 120
        return str(
            int(command[1].split("/")[-1][0]) * 10 + int(command[2].split("/")[-1][0])
        )

    monkeypatch.setattr("fplink.backends.scoring.run_checked", score)
    result = mock_backend.score_matrix(
        paths[:2], paths[1:], tmp_path / "scores.csv", workers=2
    )
    assert result.status == "complete" and result.shape == [2, 2]
    rows = list(csv.DictReader((tmp_path / "scores.csv").open()))
    assert [int(row["score"]) for row in rows] == [1, 2, 11, 12]
    paths[1].path.write_text("corrupt")
    failed = mock_backend.score_matrix(paths[:2], paths[1:], tmp_path / "failed.csv")
    assert failed.status == "incomplete" and failed.failed_pairs == 3
    bad_rows = list(csv.DictReader((tmp_path / "failed.csv").open()))
    assert all(row["score"] == "" for row in bad_rows if row["status"] == "failed")
    empty = mock_backend.score_matrix(paths[:1], [], tmp_path / "empty.csv")
    assert empty.status == "empty" and empty.shape == [1, 0]
    zero = mock_backend.score_matrix(paths[:1], paths[:1], tmp_path / "zero.csv")
    assert zero.status == "complete"
    assert list(csv.DictReader((tmp_path / "zero.csv").open()))[0]["score"] == "0"
    with pytest.raises(ResourceError, match="Duplicate"):
        mock_backend.score_matrix([paths[0], paths[0]], [], tmp_path / "dupe.csv")
    incompatible = paths[0].model_copy(update={"compatibility_fingerprint": "b" * 64})
    with pytest.raises(ResourceError, match="Incompatible"):
        mock_backend.score_matrix(
            [incompatible], paths[:1], tmp_path / "incompatible.csv"
        )


def test_copied_export_without_raw_or_private(
    prepared, captures, mock_backend, monkeypatch, tmp_path
):
    extract_run(prepared)
    destination = tmp_path / "copied"
    shutil.copytree(prepared / "attack/nbis", destination)
    # Remove every raw/private input so accidental scorer access cannot succeed.
    shutil.rmtree(captures)
    shutil.rmtree(prepared)
    config, refs = load_export(destination)
    assert config.threshold is None
    monkeypatch.setattr("fplink.backends.scoring.run_checked", lambda *a, **k: "42")
    result = mock_backend.score_matrix(refs["b"], refs["a"], tmp_path / "isolated.csv")
    assert result.status == "complete" and result.shape == [5, 5]
