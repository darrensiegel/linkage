"""Phase 3 AC-001, AC-002, AC-003, AC-004: diagnostic capture inventory."""

import shutil

import pytest
from PIL import Image

from fplink.datasets.fvc import inventory
from fplink.datasets.manifest import read_captures, write_inventory
from fplink.datasets.preparation import inspect_dataset
from fplink.errors import ConfigError, ResourceError


def test_roundtrip_and_determinism(captures, tmp_path):
    first = inventory(captures)
    assert first.summary["captures"] == 80 and first.summary["fingers"] == 10
    assert not first.missing and not first.rejected
    record = first.records[0]
    assert record.subject_id is None and record.encounter_id is None
    assert record.finger_position is None and record.dpi == 500
    assert record.subject_group_id.startswith("fvc2002-db1-b:")
    write_inventory(tmp_path, first)
    assert read_captures(tmp_path / "inventory.csv") == first.records
    assert inventory(captures).identity == first.identity


def test_duplicates_bad_names_missing_and_dpi(captures):
    shutil.copyfile(captures / "101_1.tif", captures / "102_1.tif")
    (captures / "110_8.tif").unlink()
    (captures / "garbage.tif").write_text("not image")
    Image.new("L", (388, 374)).save(captures / "103_1.tif", dpi=(72, 72))
    data = inventory(captures)
    reasons = [r.reason for r in data.rejected]
    assert sum("duplicate" in r for r in reasons) == 2
    assert any("DPI" in r for r in reasons)
    assert len(data.missing) == 4


def test_links_not_followed(captures):
    (captures / "link").symlink_to(captures, target_is_directory=True)
    data = inventory(captures)
    assert len(data.records) == 80
    assert data.rejected[0].reason == "unsafe entry"


def test_inspect_incomplete_without_registration(phase3_config, captures):
    (captures / "110_8.tif").unlink()
    result = inspect_dataset(phase3_config)
    assert result["captures"] == 79 and result["missing"] == 1
    work = phase3_config.runtime.work_dir
    assert not (work / "resources.lock.json").exists()
    assert not (work / "runs").exists()


def test_conflicts_and_managed_safety(phase3_config, captures):
    phase3_config.resources.archive = captures / "101_1.tif"
    with pytest.raises(ConfigError):
        inspect_dataset(phase3_config)
    phase3_config.resources.archive = None
    phase3_config.runtime.work_dir = captures
    with pytest.raises(ResourceError):
        inspect_dataset(phase3_config)
