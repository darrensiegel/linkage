"""AC-014..016, AC-030: group allocation consumes canonical pairs only."""

import secrets
from collections import Counter
from decimal import ROUND_FLOOR, Decimal
from typing import Literal

from fplink.config import Model, ProtocolConfig
from fplink.datasets.contracts import PreparedDataset
from fplink.errors import ResourceError
from fplink.protocol.partition import Intent, rng, validate_protocol
from fplink.resource_io import fingerprint


class FrozenProtocolV2(Model):
    schema_version: Literal[2] = 2
    selection_version: Literal["group-main-v1"] = "group-main-v1"
    inventory_fingerprint: str
    seed: int
    settings: dict
    groups: dict[str, dict[str, list[str]]]
    slots: list[Intent]
    exclusions: dict[str, str]
    counts: dict


def allocate(n: int, fractions: list[float | Decimal]) -> list[int]:
    raw = [Decimal(str(f)) * n for f in fractions]
    counts = [int(x.to_integral_value(rounding=ROUND_FLOOR)) for x in raw]
    order = sorted(range(len(raw)), key=lambda i: (-(raw[i] - counts[i]), i))
    for i in order[: n - sum(counts)]:
        counts[i] += 1
    return counts


def select_groups(
    data: PreparedDataset,
    protocol: ProtocolConfig,
    *,
    identity_nonce: str | None = None,
) -> FrozenProtocolV2:
    if (
        protocol.mode != "main"
        or not protocol.require_distinct_impressions
        or not protocol.forbid_duplicate_hashes
    ):
        raise ResourceError("Main allocation requires distinct acquisitions/hashes")
    if any(r.reason == "unsafe entry" for r in data.inventory.rejected):
        raise ResourceError("Unsafe inventory entries prevent preparation")
    eligible = sorted(data.pairs)
    rng(protocol.seed, "groups").shuffle(eligible)
    split_sizes = allocate(
        len(eligible),
        [
            Decimal(str(protocol.calibration_fraction)),
            Decimal(1) - Decimal(str(protocol.calibration_fraction)),
        ],
    )
    fractions = list(protocol.union_fractions.model_dump().values())
    sizes = [allocate(n, fractions) for n in split_sizes]
    if any(n <= 0 for c in sizes for n in c):
        raise ResourceError(
            f"Insufficient eligible groups ({len(eligible)}): empty required allocation; supply explicit valid protocol fractions"
        )
    private_entropy = int(identity_nonce or secrets.token_hex(32), 16)
    ids = rng(private_entropy, "opaque-records")
    templates = rng(private_entropy, "opaque-templates")
    names = rng(private_entropy, "fictional-names")
    groups = {}
    counts = {}
    slots = []
    offset = 0
    for split, split_size, c in zip(
        ("calibration", "test"), split_sizes, sizes, strict=True
    ):
        members = eligible[offset : offset + split_size]
        offset += split_size
        rng(protocol.seed, "membership:" + split).shuffle(members)
        groups[split] = {}
        cursor = 0
        for membership, n in zip(("overlap", "a_only", "b_only"), c, strict=True):
            chosen = members[cursor : cursor + n]
            cursor += n
            groups[split][membership] = chosen
            for group in chosen:
                pair = data.pairs[group]
                sides: list[Literal["a", "b"]] = (
                    ["a", "b"]
                    if membership == "overlap"
                    else ["a"]
                    if membership == "a_only"
                    else ["b"]
                )
                for side in sides:
                    slots.append(
                        Intent(
                            record_id=f"{ids.getrandbits(128):032x}",
                            template_id=f"{templates.getrandbits(128):032x}",
                            split=split,
                            side=side,
                            membership=membership,
                            capture=pair.a if side == "a" else pair.b,
                            fictional_identity=f"Fictional Person {names.getrandbits(64):016x}"
                            if side == "a"
                            else None,
                            fictional_service_label="Fictional sensitive-service membership"
                            if side == "b"
                            else None,
                        )
                    )
        a, b = c[0] + c[1], c[0] + c[2]
        counts[split] = {
            "overlap": c[0],
            "a_only": c[1],
            "b_only": c[2],
            "union": sum(c),
            "a": a,
            "b": b,
            "known_probe_prevalence": c[0] / b,
        }
    ordered = []
    for split in ("calibration", "test"):
        for side in ("a", "b"):
            subset = [s for s in slots if s.split == split and s.side == side]
            rng(private_entropy, f"order:{split}:{side}").shuffle(subset)
            ordered.extend(subset)
    selected_captures = [slot.capture for slot in ordered]
    selected_summary = {
        "captures": len(selected_captures),
        "people": len({r.subject_id for r in selected_captures if r.subject_id}),
        "fingers": len({r.finger_id for r in selected_captures}),
        "devices": dict(
            sorted(Counter(r.device_id for r in selected_captures).items())
        ),
        "capture_types": dict(
            sorted(Counter(r.capture_type for r in selected_captures).items())
        ),
        "dpi": dict(sorted(Counter(str(r.dpi) for r in selected_captures).items())),
    }
    selected_context = {
        **data.context,
        "selection": data.settings,
        "selected_summary": selected_summary,
        "eligible_groups": len(eligible),
        "exclusion_counts": dict(Counter(data.exclusions.values())),
    }
    result = FrozenProtocolV2(
        inventory_fingerprint=data.inventory.identity,
        seed=protocol.seed,
        settings={
            **data.settings,
            "split_unit": data.split_unit,
            "protocol": protocol.model_dump(),
            "dataset_context": selected_context,
            "selection_fingerprint": fingerprint(
                {k: v.model_dump(mode="json") for k, v in sorted(data.pairs.items())}
            ),
        },
        groups=groups,
        slots=ordered,
        exclusions=data.exclusions,
        counts=counts,
    )
    validate_protocol(result)
    return result
