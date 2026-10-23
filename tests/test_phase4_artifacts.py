"""Phase 4 AC-007, AC-023, AC-024: exact integrity without raw access."""

import shutil

import pytest

from fplink.errors import ResourceError
from fplink.protocol.enrollment import extract_run
from fplink.protocol.stages import exact_files, load_enrollment, load_stage, seal_stage


def test_enrollment_without_raw(prepared, captures):
    extract_run(prepared)
    shutil.rmtree(captures)
    assert len(load_enrollment(prepared)[1].slots) == 16


def test_exact_sealed_stage(tmp_path):
    (tmp_path / "data.json").write_text("{}")
    sealed = seal_stage(tmp_path, "test", {"input": "hash"})
    assert load_stage(tmp_path, "test").identity == sealed.identity
    (tmp_path / "__pycache__").mkdir()
    (tmp_path / "__pycache__/secret").write_text("private")
    with pytest.raises(ResourceError):
        load_stage(tmp_path, "test")
    (tmp_path / "link").symlink_to(tmp_path / "data.json")
    with pytest.raises(ResourceError):
        exact_files(tmp_path)
