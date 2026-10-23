"""Phase 2 AC-008..011: public subset validation and offline imports."""

import zipfile

import pytest
from PIL import Image

from fplink.config import resolve_config
from fplink.datasets.fvc import validate
from fplink.errors import ConfigError, ResourceError
from fplink.resources import fetch_fvc


@pytest.fixture
def fvc_root(tmp_path):
    root = tmp_path / "data"
    root.mkdir()
    for finger in range(101, 111):
        for impression in range(1, 9):
            Image.new("L", (388, 374), impression).save(
                root / f"{finger}_{impression}.tif", compression="tiff_deflate"
            )
    return root


def test_validate_and_missing_image(fvc_root):
    assert validate(fvc_root)["fingers"] == 10
    (fvc_root / "101_1.tif").unlink()
    with pytest.raises(ResourceError, match="80 images"):
        validate(fvc_root)


def test_offline_archive_import_and_cache(tmp_path, fvc_root, monkeypatch):
    archive = tmp_path / "input.zip"
    with zipfile.ZipFile(archive, "w") as stream:
        for path in fvc_root.iterdir():
            stream.write(path, path.name)
    original = archive.read_bytes()
    config = resolve_config(
        overrides={
            "runtime": {"work_dir": tmp_path / "work", "offline": True},
            "resources": {"archive": archive},
        }
    )
    first = fetch_fvc(config)
    second = fetch_fvc(config)
    assert first.action == "imported" and second.action == "reused"
    assert first.fingerprint == second.fingerprint
    assert archive.read_bytes() == original
    assert not list((config.runtime.work_dir / "runs").iterdir())


def test_nist_fetch_no_network_or_writes(tmp_path):
    config = resolve_config(
        overrides={
            "dataset": {"name": "nist-sd302", "root": tmp_path},
            "runtime": {"work_dir": tmp_path / "work"},
        }
    )
    with pytest.raises(ResourceError, match="NIST"):
        fetch_fvc(config)
    assert not (tmp_path / "work").exists()


def test_conflicting_sources_no_writes(tmp_path, fvc_root):
    archive = tmp_path / "input.zip"
    archive.touch()
    config = resolve_config(
        overrides={
            "dataset": {"root": fvc_root},
            "resources": {"archive": archive},
            "runtime": {"work_dir": tmp_path / "work"},
        }
    )
    with pytest.raises(ConfigError, match="Choose one"):
        fetch_fvc(config)
    assert not (tmp_path / "work").exists()


def test_tiff_extension_sample_selection(fvc_root):
    from fplink.datasets.fvc import samples

    for path in list(fvc_root.iterdir()):
        path.rename(path.with_suffix(".tiff"))
    assert validate(fvc_root)["images"] == 80
    assert [path.name for path in samples({"paths": {"root": str(fvc_root)}})] == [
        "101_1.tiff",
        "101_2.tiff",
    ]
