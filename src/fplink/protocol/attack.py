"""Phase 4 AC-006..008: separately finalized, strict schema-2 test packages."""

from __future__ import annotations

import shutil
from pathlib import Path
from typing import Annotated, Literal

from pydantic import Field, ValidationError

from fplink.artifacts import bundle, checked_path, read_rows
from fplink.backends.base import TemplateRef
from fplink.backends.registry import validate_template
from fplink.config import Model
from fplink.errors import ResourceError
from fplink.protocol.export import load_export, record_models
from fplink.protocol.search import DecisionPolicy
from fplink.protocol.stages import exact_files
from fplink.resource_io import atomic_json, digest, fingerprint


class AttackConfig(Model):
    schema_version: Literal[2] = 2
    backend: Literal["nbis"] = "nbis"
    compatibility_fingerprint: str = Field(pattern=r"^[0-9a-f]{64}$")
    metric: Literal["BOZORTH3 similarity"] = "BOZORTH3 similarity"
    higher_is_more_similar: Literal[True] = True
    coordinates: Literal["NBIS defaults; no -m1"] = "NBIS defaults; no -m1"
    policy: DecisionPolicy
    origin: Literal["search_calibrated", "fixed"]
    decision_identity: str = Field(pattern=r"^[0-9a-f]{64}$")
    intended: dict[str, int]
    exported: dict[str, int]
    coverage_complete: bool
    record_hashes: dict[str, str]
    template_hashes: dict[str, str]
    package_id: str = Field(pattern=r"^[0-9a-f]{64}$")


class NeuralAttackConfig(Model):
    state: Literal["finalized"] = "finalized"
    schema_version: Literal[3] = 3
    backend: Literal["deepprint"] = "deepprint"
    compatibility_fingerprint: str = Field(pattern=r"^[0-9a-f]{64}$")
    metric: Literal["DeepPrint branch-concatenated dot product"] = (
        "DeepPrint branch-concatenated dot product"
    )
    higher_is_more_similar: Literal[True] = True
    coordinates: Literal["deepprint-texminu-512-dot-v1"] = (
        "deepprint-texminu-512-dot-v1"
    )
    policy: DecisionPolicy
    origin: Literal["search_calibrated", "fixed"]
    decision_identity: str = Field(pattern=r"^[0-9a-f]{64}$")
    intended: dict[str, int]
    exported: dict[str, int]
    coverage_complete: bool
    record_hashes: dict[str, str]
    template_hashes: dict[str, str]
    package_id: str = Field(pattern=r"^[0-9a-f]{64}$")


class WeightedNeuralAttackConfig(Model):
    state: Literal["finalized"] = "finalized"
    schema_version: Literal[4] = 4
    backend: Literal["deepprint"] = "deepprint"
    compatibility_fingerprint: str = Field(pattern=r"^[0-9a-f]{64}$")
    metric: Literal["DeepPrint weighted branch dot product"] = (
        "DeepPrint weighted branch dot product"
    )
    higher_is_more_similar: Literal[True] = True
    coordinates: Literal["deepprint-texminu-512-dot-v1"] = (
        "deepprint-texminu-512-dot-v1"
    )
    policy: DecisionPolicy
    origin: Literal["search_calibrated", "fixed"]
    decision_identity: str = Field(pattern=r"^[0-9a-f]{64}$")
    intended: dict[str, int]
    exported: dict[str, int]
    coverage_complete: bool
    record_hashes: dict[str, str]
    template_hashes: dict[str, str]
    package_id: str = Field(pattern=r"^[0-9a-f]{64}$")
    texture_weight: Annotated[float, Field(ge=0, le=1, allow_inf_nan=False)]


class ProtectionInfo(Model):
    recipe: Literal["deepprint-branch-orthogonal-v1"] = "deepprint-branch-orthogonal-v1"
    condition: Literal[
        "shared", "application_specific", "exposed", "legitimate_a", "legitimate_b"
    ]
    source_package_id: str = Field(pattern=r"^[0-9a-f]{64}$")


class ProtectedNeuralAttackConfig(NeuralAttackConfig):
    schema_version: Literal[5] = 5  # ty: ignore[invalid-attribute-override]
    protection: ProtectionInfo


class ProtectedWeightedNeuralAttackConfig(WeightedNeuralAttackConfig):
    schema_version: Literal[6] = 6  # ty: ignore[invalid-attribute-override]
    protection: ProtectionInfo


class IoMInfo(Model):
    condition: Literal["same_key", "independent_keys"]
    source_package_id: str = Field(pattern=r"^[0-9a-f]{64}$")


class IoMAttackConfig(NeuralAttackConfig):
    schema_version: Literal[8] = 8  # ty: ignore[invalid-attribute-override]
    metric: Literal["DeepPrint GRP-IoM index agreement"] = (  # ty: ignore[invalid-attribute-override]
        "DeepPrint GRP-IoM index agreement"
    )
    coordinates: Literal["deepprint-grp-iom-direct-v1"] = "deepprint-grp-iom-direct-v1"  # ty: ignore[invalid-attribute-override]
    iom: IoMInfo


def attack_config(value):
    model = {
        2: AttackConfig,
        3: NeuralAttackConfig,
        4: WeightedNeuralAttackConfig,
        5: ProtectedNeuralAttackConfig,
        6: ProtectedWeightedNeuralAttackConfig,
        8: IoMAttackConfig,
    }.get(value.get("schema_version"))
    if model is None:
        raise ResourceError("Unsupported attack schema")
    return model.model_validate(value)


def finalize_attack(enrollment_export: Path, decision, output: Path) -> AttackConfig:
    if decision.policy is None or decision.status == "blocked":
        raise ResourceError(
            "Cannot finalize attack without supported explicit decision policy"
        )
    original, _ = load_export(enrollment_export)
    if getattr(decision, "texture_weight", None) != getattr(
        original, "texture_weight", None
    ):
        raise ResourceError("Calibration/export scoring weight mismatch")
    if decision.backend_fingerprint != original.compatibility_fingerprint:
        raise ResourceError("Calibration/enrollment backend mismatch")
    output = output.absolute()
    with bundle(output, Path(output.anchor)) as stage:
        for name in ["a_records.jsonl", "b_records.jsonl"]:
            shutil.copyfile(enrollment_export / name, stage / name)
        if (enrollment_export / "templates").exists():
            shutil.copytree(enrollment_export / "templates", stage / "templates")
        content = {
            "schema_version": 2
            if original.backend == "nbis"
            else original.schema_version,
            "backend": original.backend,
            "compatibility_fingerprint": original.compatibility_fingerprint,
            "metric": original.metric,
            "higher_is_more_similar": True,
            "coordinates": original.coordinates,
            "policy": decision.policy.model_dump(),
            "origin": "fixed" if decision.method == "fixed" else "search_calibrated",
            "decision_identity": decision.identity,
            "intended": original.intended,
            "exported": original.exported,
            "coverage_complete": original.enrollment_status == "complete"
            and decision.status == "complete",
            "record_hashes": {
                n: digest(stage / n) for n in ("a_records.jsonl", "b_records.jsonl")
            },
            "template_hashes": original.template_hashes,
        }
        if original.backend == "deepprint":
            content["state"] = "finalized"
        weight = getattr(original, "texture_weight", None)
        if weight is not None:
            content["texture_weight"] = weight
        config = attack_config({**content, "package_id": fingerprint(content)})
        atomic_json(stage / "score_config.json", config.model_dump(mode="json"))
        load_attack(stage)
    return config


def load_attack(
    root: Path,
) -> tuple[
    AttackConfig | NeuralAttackConfig | WeightedNeuralAttackConfig,
    dict[str, list[TemplateRef]],
]:
    root = root.absolute()
    try:
        files = exact_files(root)
        from fplink.artifacts import read_json

        config = attack_config(read_json(root / "score_config.json"))
        validate = None
        if isinstance(config, IoMAttackConfig):
            from fplink.backends.iom_scoring import validate_code

            validate = validate_code
            if config.policy.value is not None and not 0 <= config.policy.value <= 1:
                raise ResourceError("Invalid IoM threshold")
        if (
            fingerprint(config.model_dump(mode="json", exclude={"package_id"}))
            != config.package_id
        ):
            raise ResourceError("Attack package identity mismatch")
        expected_records = {"a_records.jsonl", "b_records.jsonl"}
        if (
            set(config.record_hashes) != expected_records
            or set(config.intended) != {"a", "b"}
            or set(config.exported) != {"a", "b"}
        ):
            raise ResourceError("Invalid package record/count declarations")
        if any(files.get(n) != sha for n, sha in config.record_hashes.items()):
            raise ResourceError("Attack records hash mismatch")
        used = set()
        ids = set()
        refs = {}
        for side, model in zip(("a", "b"), record_models(config.backend), strict=True):
            refs[side] = []
            for row in read_rows(root / f"{side}_records.jsonl"):
                parsed = model.model_validate(row)
                if parsed.record_id in ids or parsed.template_ref in used:
                    raise ResourceError("Duplicate attack record/template")
                ids.add(parsed.record_id)
                used.add(parsed.template_ref)
                path = checked_path(root, parsed.template_ref)
                if validate is None:
                    validate_template(path, config.backend)
                else:
                    validate(path)
                sha = config.template_hashes.get(parsed.template_ref)
                if files.get(parsed.template_ref) != sha or sha is None:
                    raise ResourceError("Attack template hash mismatch")
                refs[side].append(
                    TemplateRef(
                        record_id=parsed.record_id,
                        path=path,
                        sha256=sha,
                        compatibility_fingerprint=config.compatibility_fingerprint,
                    )
                )
            if (
                len(refs[side]) != config.exported[side]
                or not 0 <= config.exported[side] <= config.intended[side]
            ):
                raise ResourceError("Attack coverage mismatch")
        if set(config.template_hashes) != used or set(
            files
        ) != used | expected_records | {"score_config.json"}:
            raise ResourceError("Unexpected attack package files")
        if any(
            p.is_dir() and p.relative_to(root).as_posix() != "templates"
            for p in root.rglob("*")
        ):
            raise ResourceError("Unexpected attack package directory")
        return config, refs
    except (ValidationError, ValueError, KeyError, TypeError, OSError) as exc:
        raise ResourceError("Invalid finalized attack package") from exc
