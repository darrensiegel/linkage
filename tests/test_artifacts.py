"""Phase 3 AC-021, AC-022: collision and publication safety."""

import pytest

from fplink.artifacts import bundle, checked_path, guard
from fplink.errors import ResourceError


def test_bundle_collision_and_failure(tmp_path):
    dest = tmp_path / "run"
    with pytest.raises(OSError):
        with bundle(dest, tmp_path) as stage:
            (stage / "a").write_text("partial")
            raise OSError("disk failure")
    assert not dest.exists()
    with bundle(dest, tmp_path) as stage:
        (stage / "a").write_text("complete")
    with pytest.raises(ResourceError):
        with bundle(dest, tmp_path):
            pass
    assert (dest / "a").read_text() == "complete"


def test_guard_and_paths(tmp_path):
    with guard(tmp_path / ".guard"):
        with pytest.raises(ResourceError):
            with guard(tmp_path / ".guard"):
                pass
    for relative in ["../escape", "/absolute"]:
        with pytest.raises(ResourceError):
            checked_path(tmp_path, relative)
