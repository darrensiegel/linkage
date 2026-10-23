"""Phase 5 AC-001..009, AC-024, AC-025: invented metadata and non-biometric pixels."""

import csv
import zipfile
from pathlib import Path

import pytest
from PIL import Image

from fplink.datasets.local_import import unpack
from fplink.datasets.nist import inventory
from fplink.errors import ResourceError
from fplink.resource_io import digest


def image(
    root, subject="90000001", device="U", dpi=500, code="02", representation="roll"
):
    source = (
        "plain"
        if device in "KLMP"
        else "slap"
        if representation == "slap-segmented"
        else representation
    )
    base = f"images/baseline/{device}/{dpi}/{representation}/png"
    if device in "KLMP":
        base = f"images/auxiliary/flat/{device}/{dpi}/plain/png"
    path = root / base / f"{subject}_{device}_{dpi}_{source}_{code}.png"
    path.parent.mkdir(parents=True, exist_ok=True)
    pic = Image.new("L", (64, 80), 127)
    pic.putpixel((0, 0), ord(device))
    pic.putpixel((1, 0), int(subject) % 255)
    pic.putpixel((2, 0), int(code))
    pic.save(path, dpi=(dpi, dpi))
    return path


@pytest.mark.parametrize(
    "device,representation",
    [
        ("U", "roll"),
        ("V", "roll"),
        ("R", "slap-segmented"),
        ("S", "slap-segmented"),
        ("K", "plain"),
        ("L", "plain"),
        ("M", "plain"),
        ("P", "plain"),
    ],
)
def test_documented_patterns(tmp_path, device, representation):
    p = image(tmp_path, device=device, representation=representation)
    data = inventory(tmp_path)
    assert len(data.records) == 1 and not data.rejected
    assert data.summary["identity_unit"] == "person split; physical-finger linkage"
    r = data.records[0]
    assert r.finger_position == "right_index" and r.subject_id == r.subject_group_id
    assert r.width == 64 and r.dpi == 500 and r.source_sha256 == digest(p)


def test_dpi_variants_are_one_acquisition(tmp_path):
    image(tmp_path, dpi=500)
    image(tmp_path, dpi=1000)
    data = inventory(tmp_path)
    assert len(data.records) == 2
    assert len({r.impression_id for r in data.records}) == 1
    assert len({r.sample_id for r in data.records}) == 2


@pytest.mark.parametrize("header", ["sha256", "checksum"])
def test_checksum_and_mismatch(tmp_path, header):
    p = image(tmp_path)
    table = p.parent.parent / "checksum_U.csv"
    with table.open("w") as f:
        writer = csv.writer(f)
        writer.writerow([header, "filename"])
        writer.writerow([digest(p), p.name])
    assert len(inventory(tmp_path).records) == 1
    table.write_text(f"{header},filename\n" + "a" * 64 + "," + p.name + "\n")
    assert not inventory(tmp_path).records
    assert "checksum mismatch" in inventory(tmp_path).rejected[0].reason


def test_unsupported_unsafe_and_conflicting_dpi(tmp_path):
    p = image(tmp_path)
    Image.new("L", (2, 2)).save(p, dpi=(1000, 1000))
    image(tmp_path, device="R", representation="slap")
    (tmp_path / "link").symlink_to("/etc/passwd")
    data = inventory(tmp_path)
    assert not data.records and len(data.rejected) == 3


def test_safe_local_unpack(tmp_path):
    source = tmp_path / "source"
    source.mkdir()
    archive = source / "data.zip"
    with zipfile.ZipFile(archive, "w") as z:
        z.writestr("notice.txt", "notice")
    before = digest(archive)
    result = unpack(archive, tmp_path / "expanded", 1024, before)
    assert (Path(result["root"]) / "notice.txt").read_text() == "notice"
    assert digest(archive) == before
    with pytest.raises(ResourceError):
        unpack(archive, source / "expanded", 1024)
    with pytest.raises(ResourceError):
        unpack(archive, tmp_path / "too-small", 1)
    assert not (tmp_path / "too-small").exists()
