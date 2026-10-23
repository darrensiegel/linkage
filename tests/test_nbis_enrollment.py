"""Phase 3 AC-012, AC-013, AC-014, AC-015, AC-021: backend boundary/cache."""

import pytest

from fplink.backends.base import CaptureInput
from fplink.backends.enrollment_cache import extract_cached
from fplink.backends.nbis import validate_xyt
from fplink.datasets.fvc import inventory
from fplink.errors import ResourceError


def test_extraction_and_success_only_cache(captures, tmp_path, mock_backend):
    capture = inventory(captures).records[0]
    sample = CaptureInput(path=captures / capture.relative_path, capture=capture)
    result, path = extract_cached(
        mock_backend, sample, tmp_path / "cache", tmp_path / "diagnostics1", "a" * 64
    )
    assert result.status == "success" and result.minutiae_count == 2 and path.is_file()
    again, reused = extract_cached(
        mock_backend, sample, tmp_path / "cache", tmp_path / "diagnostics2", "a" * 64
    )
    assert again.cached and path == reused and not (tmp_path / "diagnostics2").exists()
    path.write_text("corrupt")
    refreshed, path2 = extract_cached(
        mock_backend, sample, tmp_path / "cache", tmp_path / "diagnostics3", "a" * 64
    )
    assert not refreshed.cached and refreshed.status == "success" and path2 != path
    sample.path.write_text("changed")
    failed, path3 = extract_cached(
        mock_backend, sample, tmp_path / "cache", tmp_path / "diagnostics4", "a" * 64
    )
    assert failed.status == "failed" and path3 is None


@pytest.mark.parametrize(
    "content",
    ["", "1 2 3", "1 2 xx 4\n1 2 3 4", "1 2 360 5\n2 3 4 5", "388 2 3 4\n1 2 3 4"],
)
def test_invalid_templates(tmp_path, content):
    path = tmp_path / "bad.xyt"
    path.write_text(content)
    with pytest.raises(ResourceError):
        validate_xyt(path, 388, 374)


def test_failure_never_cached_as_success(captures, tmp_path, mock_backend, monkeypatch):
    def fail(*args, **kwargs):
        raise ResourceError("tool failed")

    monkeypatch.setattr("fplink.backends.nbis.run_checked", fail)
    capture = inventory(captures).records[0]
    sample = CaptureInput(path=captures / capture.relative_path, capture=capture)
    for index in range(2):
        result, template = extract_cached(
            mock_backend,
            sample,
            tmp_path / "cache",
            tmp_path / f"diagnostics{index}",
            "a" * 64,
        )
        assert result.status == "failed" and not result.cached and template is None
    assert len(list((tmp_path / "cache").glob("*/*/result.json"))) == 2


def test_cache_ancestor_symlink_no_external_writes(captures, tmp_path, mock_backend):
    external = tmp_path / "external"
    external.mkdir()
    parent = tmp_path / "work/cache"
    parent.mkdir(parents=True)
    (parent / "enrollment").symlink_to(external, target_is_directory=True)
    capture = inventory(captures).records[0]
    sample = CaptureInput(path=captures / capture.relative_path, capture=capture)
    with pytest.raises(ResourceError, match="symlink"):
        extract_cached(
            mock_backend,
            sample,
            parent / "enrollment/nbis",
            tmp_path / "diagnostics",
            "a" * 64,
        )
    assert list(external.iterdir()) == []


def test_source_mutation_during_extraction_is_failed(
    captures, tmp_path, mock_backend, monkeypatch
):
    from pathlib import Path

    capture = inventory(captures).records[0]
    sample = CaptureInput(path=captures / capture.relative_path, capture=capture)

    def mutate(command, **kwargs):
        if command[0].endswith("mindtct"):
            Path(command[-1]).with_suffix(".xyt").write_text(
                "10 20 30 40\n50 60 70 80\n"
            )
            sample.path.write_text("changed during inference")
        return ""

    monkeypatch.setattr("fplink.backends.nbis.run_checked", mutate)
    result, template = extract_cached(
        mock_backend, sample, tmp_path / "cache", tmp_path / "diagnostics", "a" * 64
    )
    assert result.status == "failed" and template is None
    assert not list((tmp_path / "cache").glob("*/*/template.xyt"))
