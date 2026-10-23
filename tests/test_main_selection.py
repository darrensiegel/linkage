"""AC-014..016: exact allocation and group separation, no scores involved."""

import pytest
from test_nist_inventory import image
from test_nist_manifest import config

from fplink.datasets.adapters import prepare_dataset
from fplink.datasets.preparation import resolve_inventory
from fplink.errors import ResourceError
from fplink.protocol.partition import load_protocol
from fplink.protocol.selection import allocate, select_groups


def population(root, n=40):
    for i in range(n):
        for device in ["U", "V"]:
            for code in ["02", "03"]:
                image(root, subject=f"{90000000 + i:08}", device=device, code=code)


def test_main_counts_separation_and_readback(tmp_path):
    root = tmp_path / "data"
    population(root)
    c = config(root, tmp_path, a_device="U", b_device="V")
    r, d, _ = resolve_inventory(c)
    prepared = prepare_dataset(c, r, d)
    p = select_groups(prepared, c.protocol)
    assert len(p.slots) == 64
    assert [p.counts["calibration"][k] for k in ["overlap", "a_only", "b_only"]] == [
        7,
        3,
        2,
    ]
    assert [p.counts["test"][k] for k in ["overlap", "a_only", "b_only"]] == [17, 6, 5]
    assert len({s.capture.subject_id for s in p.slots}) == 40
    assert {s.capture.finger_position for s in p.slots} == {"right_index"}
    assert load_protocol(p.model_dump()).model_dump() == p.model_dump()
    other = select_groups(prepared, c.protocol)
    assert p.groups == other.groups
    assert {s.record_id for s in p.slots}.isdisjoint({s.record_id for s in other.slots})
    mutated = p.model_dump()
    mutated["counts"]["test"]["union"] = 1
    with pytest.raises(ResourceError):
        load_protocol(mutated)


def test_insufficient_groups_and_rounding(tmp_path):
    assert allocate(5, [0.5, 0.5]) == [3, 2]
    root = tmp_path / "data"
    population(root, 3)
    c = config(root, tmp_path)
    r, d, _ = resolve_inventory(c)
    with pytest.raises(ResourceError, match="Insufficient"):
        select_groups(prepare_dataset(c, r, d), c.protocol)


def test_relocated_root_preserves_scientific_selection(tmp_path):
    import shutil

    first = tmp_path / "first"
    population(first)
    second = tmp_path / "unrelated" / "moved"
    shutil.copytree(first, second)
    protocols = []
    identities = []
    for root in [first, second]:
        c = config(root, tmp_path, a_device="U", b_device="V")
        r, d, _ = resolve_inventory(c)
        identities.append(d.identity)
        protocols.append(
            select_groups(
                prepare_dataset(c, r, d), c.protocol, identity_nonce="01" * 32
            )
        )
    assert identities[0] == identities[1]
    assert protocols[0].model_dump() == protocols[1].model_dump()
