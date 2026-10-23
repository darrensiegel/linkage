"""Phase 3 AC-005, AC-006, AC-007, AC-008, AC-009, AC-010: cohort invariants."""

import pytest
from hypothesis import given
from hypothesis import strategies as st

from fplink.config import ProtocolConfig
from fplink.datasets.fvc import inventory
from fplink.errors import ResourceError
from fplink.protocol.partition import partition


def test_default_cohorts_and_opaque_ids(captures):
    data = inventory(captures)
    protocol = partition(data, ProtocolConfig(mode="smoke"), identity_nonce="aa")
    assert len(protocol.slots) == 16
    assert protocol.counts["calibration"]["a"] == 3
    assert protocol.counts["test"]["b"] == 5
    assert protocol.counts["test"]["known_probe_prevalence"] == 0.8
    assert len({s.capture.source_sha256 for s in protocol.slots}) == 16
    assert len({s.record_id for s in protocol.slots}) == 16
    assert all(s.capture.subject_id is None for s in protocol.slots)
    data.records.reverse()
    assert (
        partition(data, ProtocolConfig(mode="smoke"), identity_nonce="aa").slots
        == protocol.slots
    )


@given(st.integers(min_value=0, max_value=2**32))
def test_group_disjointness(seed):
    from fplink.datasets.manifest import Capture, Inventory

    records = [
        Capture(
            sample_id=f"d:{g}:{i}",
            dataset_id="d",
            finger_id=f"d:{g}",
            subject_group_id=f"d:{g}",
            impression_id=str(i),
            relative_path=f"{g}_{i}.tif",
            source_sha256=f"{g * 10 + i:064x}",
            width=388,
            height=374,
            dpi=500,
            metadata_provenance={},
        )
        for g in range(10)
        for i in range(2)
    ]
    data = Inventory(records=records, rejected=[], missing=[], notices=[])
    result = partition(data, ProtocolConfig(mode="smoke", seed=seed))
    calibration = {
        s.capture.subject_group_id for s in result.slots if s.split == "calibration"
    }
    test = {s.capture.subject_group_id for s in result.slots if s.split == "test"}
    assert len(calibration) == 4 and len(test) == 6 and not calibration & test
    assert len({s.capture.source_sha256 for s in result.slots}) == 16


def test_insufficient_and_custom(captures):
    data = inventory(captures)
    data.records = [r for r in data.records if r.finger_id != "fvc2002-db1-b:110"]
    with pytest.raises(ResourceError, match="Insufficient"):
        partition(data, ProtocolConfig(mode="smoke"))
    protocol = ProtocolConfig(
        mode="smoke",
        smoke_counts={
            "calibration": {"overlap": 1, "a_only": 1, "b_only": 1},
            "test": {"overlap": 1, "a_only": 1, "b_only": 1},
        },
    )
    result = partition(data, protocol)
    assert len(result.slots) == 8 and len(result.exclusions) == 3


def test_private_identity_entropy_cannot_change_scientific_selection(captures):
    from fplink.protocol.partition import rng

    data = inventory(captures)
    settings = ProtocolConfig(mode="smoke")
    a = partition(data, settings, identity_nonce="ab" * 32)
    b = partition(data, settings, identity_nonce="cd" * 32)

    def selection(protocol):
        return sorted(
            (s.split, s.side, s.membership, s.capture.sample_id) for s in protocol.slots
        )

    assert selection(a) == selection(b) and a.groups == b.groups
    assert {s.record_id for s in a.slots}.isdisjoint(s.record_id for s in b.slots)
    assert {s.template_id for s in a.slots}.isdisjoint(s.template_id for s in b.slots)
    public = rng(settings.seed, "opaque-records")
    predicted = {f"{public.getrandbits(128):032x}" for _ in range(16)}
    assert predicted.isdisjoint(s.record_id for s in a.slots)
    assert [s.record_id for s in a.slots] != [s.record_id for s in b.slots]
