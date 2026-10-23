"""Phase 4 AC-006, AC-007, AC-008: schema evolution without enrollment mutation."""

import pytest

from fplink.errors import ResourceError
from fplink.protocol.attack import load_attack
from fplink.protocol.export import load_export
from fplink.protocol.stages import load_enrollment


def test_versioned_package_and_original_integrity(ready, prepared):
    config, refs = load_attack(ready)
    assert (
        config.schema_version == 2 and len(refs["b"]) == 5 and config.policy.value == 10
    )
    assert load_export(prepared / "attack/nbis")[0].threshold is None
    load_enrollment(prepared)
    with pytest.raises(ResourceError):
        load_attack(prepared / "attack/nbis")
    with pytest.raises(ResourceError):
        load_export(ready)


def test_hidden_files_and_coverage_hashes(ready):
    (ready / ".git").mkdir()
    (ready / ".git/private").write_text("truth")
    with pytest.raises(ResourceError):
        load_attack(ready)
