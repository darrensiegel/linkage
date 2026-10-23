"""AC-010..013, AC-029: source rules produce canonical pairs."""

import csv
import json

import pytest
from test_nist_inventory import image

from fplink.config import resolve_config
from fplink.datasets.adapters import prepare_dataset
from fplink.datasets.manifest import Capture
from fplink.datasets.nist import inventory
from fplink.datasets.nist_manifest import read_manifest
from fplink.datasets.preparation import resolve_inventory
from fplink.errors import ResourceError


def write_manifest(path, records, paired=True):
    with path.open("w", newline="") as f:
        w = csv.DictWriter(
            f, fieldnames=list(Capture.model_fields) + ["pair_id", "side"]
        )
        w.writeheader()
        for r in records:
            row = r.model_dump()
            row["metadata_provenance"] = json.dumps(row["metadata_provenance"])
            row.update(
                pair_id=r.finger_id if paired else "",
                side=("a" if r.device_id == "U" else "b") if paired else "",
            )
            w.writerow(row)


def config(root, tmp_path, **dataset):
    return resolve_config(
        overrides={
            "dataset": {"name": "nist-sd302", "root": root, **dataset},
            "runtime": {"work_dir": tmp_path / "work", "offline": True},
        }
    )


def test_explicit_pairs_and_filters(tmp_path):
    root = tmp_path / "data"
    image(root, device="U")
    image(root, device="V")
    data = inventory(root)
    manifest = root / "selection.csv"
    write_manifest(manifest, data.records)
    c = config(root, tmp_path, manifest=manifest, a_device="U", b_device="V")
    r, d, _ = resolve_inventory(c)
    prepared = prepare_dataset(c, r, d)
    assert len(prepared.pairs) == 1 and prepared.settings["a_device"] == "U"
    bad = config(root, tmp_path, manifest=manifest, a_device="V", b_device="U")
    with pytest.raises(ResourceError, match="conflicts"):
        prepare_dataset(bad, r, d)


def test_manifest_parent_base_and_stale_assertion(tmp_path):
    root = tmp_path / "data"
    image(root, device="U")
    image(root, device="V")
    records = inventory(root).records
    m = root / "selection.csv"
    write_manifest(m, records)
    c = resolve_config(
        overrides={
            "dataset": {"name": "nist-sd302", "manifest": m},
            "runtime": {"work_dir": tmp_path / "work"},
        }
    )
    assert c.dataset.root == root and c.dataset.inventory_scope == "manifest"
    assert len(resolve_inventory(c)[1].records) == 2
    m.write_text(m.read_text().replace(records[0].source_sha256, "a" * 64))
    with pytest.raises(ResourceError, match="row 2"):
        read_manifest(m, root)


def test_cross_finger_pair_and_duplicate_acquisitions(tmp_path):
    root = tmp_path / "data"
    image(root, device="U")
    image(root, device="V", code="03")
    records = inventory(root).records
    m = root / "selection.csv"
    write_manifest(m, records)
    with pytest.raises(ResourceError, match="exactly one"):
        read_manifest(m, root)
    root2 = tmp_path / "variants"
    image(root2, dpi=500)
    image(root2, dpi=1000)
    with pytest.raises(ResourceError, match="No eligible"):
        prepare_dataset(config(root2, tmp_path), root2, inventory(root2))


def test_global_pair_deterministic_and_known_thumb_excluded(tmp_path):
    root = tmp_path / "data"
    for device in ["U", "V", "M"]:
        image(root, device=device)
    p = prepare_dataset(config(root, tmp_path), root, inventory(root))
    assert (p.settings["a_device"], p.settings["b_device"]) == ("M", "U")
    thumbs = tmp_path / "thumbs"
    image(thumbs, device="R", code="01", representation="slap-segmented")
    image(thumbs, device="U", code="01")
    with pytest.raises(ResourceError):
        prepare_dataset(
            config(thumbs, tmp_path, finger_position="right_thumb"),
            thumbs,
            inventory(thumbs),
        )


def test_consulted_checksum_link_never_read(tmp_path, monkeypatch):
    root = tmp_path / "data"
    p = image(root)
    external = tmp_path / "outside.csv"
    external.write_text("private outside bytes")
    (p.parent.parent / "checksum_link.csv").symlink_to(external)
    from fplink import resource_io

    original = resource_io.digest

    def guarded(path):
        assert path != external and not path.is_symlink(), (
            "rejected link must never be hashed"
        )
        return original(path)

    monkeypatch.setattr(resource_io, "digest", guarded)
    with pytest.raises(ResourceError, match="symlink"):
        resolve_inventory(config(root, tmp_path))


@pytest.mark.parametrize("change", ["category", "encounter"])
def test_manifest_cannot_relabel_capture_provenance(tmp_path, change):
    root = tmp_path / "data"
    image(root, device="U")
    image(root, device="V")
    records = inventory(root).records
    if change == "category":
        records[0].metadata_provenance["subset"] = "d"
    else:
        records[0].encounter_id = "unverified-session"
    m = root / "selection.csv"
    write_manifest(m, records)
    with pytest.raises(ResourceError, match="provenance conflicts|encounter assertion"):
        read_manifest(m, root)
