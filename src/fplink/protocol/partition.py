"""Phase 3 AC-005, AC-006, AC-007, AC-008, AC-009, AC-010: frozen intent."""

from __future__ import annotations

import hashlib
import random
from collections import defaultdict
from typing import Literal

from pydantic import Field

from fplink.config import Model, ProtocolConfig
from fplink.datasets.manifest import Capture, Inventory
from fplink.errors import ConfigError, ResourceError


class Intent(Model):
    record_id: str = Field(pattern=r"^[0-9a-f]{32}$")
    template_id: str = Field(pattern=r"^[0-9a-f]{32}$")
    split: Literal["calibration", "test"]
    side: Literal["a", "b"]
    membership: Literal["overlap", "a_only", "b_only"]
    capture: Capture
    fictional_identity: str | None = None
    fictional_service_label: str | None = None


class FrozenProtocol(Model):
    schema_version: Literal[1] = 1
    selection_version: Literal["fvc-smoke-v1"] = "fvc-smoke-v1"
    inventory_fingerprint: str
    seed: int
    settings: dict
    groups: dict[str, dict[str, list[str]]]
    slots: list[Intent]
    exclusions: dict[str, str]
    counts: dict


def rng(seed: int, purpose: str) -> random.Random:
    return random.Random(
        int.from_bytes(hashlib.sha256(f"{seed}:{purpose}".encode()).digest(), "big")
    )


def partition(
    data: Inventory, protocol: ProtocolConfig, *, identity_nonce: str | None = None
) -> FrozenProtocol:
    if (
        protocol.mode != "smoke"
        or not protocol.require_distinct_impressions
        or not protocol.forbid_duplicate_hashes
    ):
        raise ConfigError("Smoke mode requires distinct impressions and hashes")
    if any(r.reason == "unsafe entry" for r in data.rejected):
        raise ResourceError("Unsafe inventory entries prevent preparation")
    by_group = defaultdict(list)
    for capture in sorted(data.records, key=lambda r: r.sample_id):
        by_group[capture.subject_group_id].append(capture)
    eligible = []
    exclusions = {}
    for group, captures in sorted(by_group.items()):
        if (
            len({r.source_sha256 for r in captures}) < 2
            or len({r.impression_id for r in captures}) < 2
        ):
            exclusions[group] = "fewer than two distinct captures/hashes"
        else:
            eligible.append(group)
    counts = protocol.smoke_counts.model_dump()
    requested = sum(sum(c.values()) for c in counts.values())
    if len(eligible) < requested:
        raise ResourceError(
            f"Insufficient eligible fingers: {len(eligible)} available, {requested} required; exclusions={exclusions}"
        )
    rng(protocol.seed, "groups").shuffle(eligible)
    groups = {}
    slots = []
    import secrets

    # Public scientific seed must not reconstruct IDs, names, or paired record order.
    private_entropy = int(identity_nonce or secrets.token_hex(32), 16)
    ids = rng(private_entropy, "opaque-records")
    template_ids = rng(private_entropy, "opaque-templates")
    names = rng(private_entropy, "fictional-names")
    offset = 0
    for split in ("calibration", "test"):
        groups[split] = {}
        for membership in ("overlap", "a_only", "b_only"):
            size = counts[split][membership]
            selected = eligible[offset : offset + size]
            offset += size
            groups[split][membership] = selected
            for group in selected:
                captures = list(by_group[group])
                rng(protocol.seed, "captures:" + group).shuffle(captures)
                sides: list[Literal["a", "b"]] = (
                    ["a", "b"]
                    if membership == "overlap"
                    else ["a"]
                    if membership == "a_only"
                    else ["b"]
                )
                for index, side in enumerate(sides):
                    slots.append(
                        Intent(
                            record_id=f"{ids.getrandbits(128):032x}",
                            template_id=f"{template_ids.getrandbits(128):032x}",
                            split=split,
                            side=side,
                            membership=membership,
                            capture=captures[index],
                            fictional_identity=f"Fictional Person {names.getrandbits(64):016x}"
                            if side == "a"
                            else None,
                            fictional_service_label="Fictional sensitive-service membership"
                            if side == "b"
                            else None,
                        )
                    )
    for group in eligible[offset:]:
        exclusions[group] = "not selected by explicit smoke counts"
    # Independently shuffle each split/side, avoiding counterpart ordering leakage.
    ordered = []
    for split in ("calibration", "test"):
        for side in ("a", "b"):
            subset = [
                slot for slot in slots if slot.split == split and slot.side == side
            ]
            rng(private_entropy, f"order:{split}:{side}").shuffle(subset)
            ordered.extend(subset)
    realized = {}
    for split in groups:
        c = counts[split]
        a, b = c["overlap"] + c["a_only"], c["overlap"] + c["b_only"]
        realized[split] = {
            **c,
            "union": sum(c.values()),
            "a": a,
            "b": b,
            "known_probe_prevalence": c["overlap"] / b,
        }
    frozen = FrozenProtocol(
        inventory_fingerprint=data.identity,
        seed=protocol.seed,
        settings={
            "smoke_counts": counts,
            "inactive": ["calibration_fraction", "union_fractions", "capture_types"],
        },
        groups=groups,
        slots=ordered,
        exclusions=exclusions,
        counts=realized,
    )
    validate_protocol(frozen)
    return frozen


def validate_protocol(protocol) -> None:
    ids = [s.record_id for s in protocol.slots]
    templates = [s.template_id for s in protocol.slots]
    hashes = [s.capture.source_sha256 for s in protocol.slots]
    if (
        len(set(ids)) != len(ids)
        or len(set(templates)) != len(templates)
        or len(set(hashes)) != len(hashes)
    ):
        raise ResourceError(
            "Protocol repeats record IDs, template IDs, or selected source hashes"
        )
    memberships = [
        g
        for split in protocol.groups.values()
        for groups in split.values()
        for g in groups
    ]
    if len(set(memberships)) != len(memberships):
        raise ResourceError("Protocol group membership overlaps")
    for split, categories in protocol.groups.items():
        for category, groups in categories.items():
            for group in groups:
                selected = [
                    s
                    for s in protocol.slots
                    if s.split == split
                    and s.membership == category
                    and s.capture.subject_group_id == group
                ]
                expected = (
                    {"a", "b"}
                    if category == "overlap"
                    else {"a"}
                    if category == "a_only"
                    else {"b"}
                )
                if {s.side for s in selected} != expected or len(selected) != len(
                    expected
                ):
                    raise ResourceError(
                        "Protocol enrollment membership is inconsistent"
                    )
                if (
                    len(selected) == 2
                    and len({s.capture.impression_id for s in selected}) != 2
                ):
                    raise ResourceError("Overlap requires distinct impressions")
    if len(protocol.slots) != sum(v["a"] + v["b"] for v in protocol.counts.values()):
        raise ResourceError("Protocol enrollment counts are inconsistent")

    if protocol.schema_version == 2:
        if set(protocol.groups) != {"calibration", "test"} or set(
            protocol.counts
        ) != set(protocol.groups):
            raise ResourceError("Protocol split/count keys are inconsistent")
        impressions = [s.capture.impression_id for s in protocol.slots]
        if len(impressions) != len(set(impressions)):
            raise ResourceError("Protocol repeats physical acquisitions")
        for split, categories in protocol.groups.items():
            if set(categories) != {"overlap", "a_only", "b_only"} or any(
                not v for v in categories.values()
            ):
                raise ResourceError("Protocol requires nonempty membership categories")
            c = {k: len(v) for k, v in categories.items()}
            a, b = c["overlap"] + c["a_only"], c["overlap"] + c["b_only"]
            expected = {
                **c,
                "union": sum(c.values()),
                "a": a,
                "b": b,
                "known_probe_prevalence": c["overlap"] / b,
            }
            if protocol.counts[split] != expected:
                raise ResourceError("Protocol realized counts changed")
            for group in (g for gs in categories.values() for g in gs):
                selected = [
                    s for s in protocol.slots if s.capture.subject_group_id == group
                ]
                if len({s.capture.finger_id for s in selected}) != 1:
                    raise ResourceError("Group contains different physical fingers")
                if protocol.settings["split_unit"] == "person" and any(
                    not s.capture.subject_id or s.capture.subject_id != group
                    for s in selected
                ):
                    raise ResourceError("Invalid person grouping")
                for slot in selected:
                    device = protocol.settings.get(slot.side + "_device")
                    if device is not None and device != slot.capture.device_id:
                        raise ResourceError("Frozen device rule changed")


def load_protocol(value):
    if value.get("schema_version") == 1:
        result = FrozenProtocol.model_validate(value)
    elif value.get("schema_version") == 2:
        from fplink.protocol.selection import FrozenProtocolV2

        result = FrozenProtocolV2.model_validate(value)
    else:
        raise ResourceError("Unsupported frozen protocol schema")
    validate_protocol(result)
    return result
