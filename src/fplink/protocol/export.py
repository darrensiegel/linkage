"""Phase 3 AC-018, AC-019, AC-020: allowlisted template-only exports."""

from __future__ import annotations

import shutil
from pathlib import Path
from typing import Annotated, Literal

from pydantic import Field, ValidationError

from fplink.artifacts import checked_path, read_json, read_rows, write_rows
from fplink.backends.base import TemplateRef
from fplink.backends.registry import validate_template
from fplink.config import Model
from fplink.errors import ResourceError
from fplink.protocol.partition import Intent
from fplink.resource_io import atomic_json, digest


class ARecord(Model):
    record_id: str = Field(pattern=r"^[0-9a-f]{32}$")
    fictional_identity: str = Field(pattern=r"^Fictional Person [0-9a-f]{16}$")
    template_ref: str = Field(pattern=r"^templates/[0-9a-f]{32}\.xyt$")


class BRecord(Model):
    record_id: str = Field(pattern=r"^[0-9a-f]{32}$")
    fictional_service_label: Literal["Fictional sensitive-service membership"]
    template_ref: str = Field(pattern=r"^templates/[0-9a-f]{32}\.xyt$")


class ScoreConfig(Model):
    schema_version: Literal[1] = 1
    backend: Literal["nbis"] = "nbis"
    compatibility_fingerprint: str = Field(pattern=r"^[0-9a-f]{64}$")
    metric: Literal["BOZORTH3 similarity"] = "BOZORTH3 similarity"
    higher_is_more_similar: Literal[True] = True
    coordinates: Literal["NBIS defaults; no -m1"] = "NBIS defaults; no -m1"
    calibration_status: Literal["uncalibrated"] = "uncalibrated"
    threshold: None = None
    intended: dict[str, int]
    exported: dict[str, int]
    enrollment_status: Literal["complete", "incomplete"]
    template_hashes: dict[str, str]


class NeuralARecord(ARecord):
    template_ref: str = Field(pattern=r"^templates/[0-9a-f]{32}\.npy$")


class NeuralBRecord(BRecord):
    template_ref: str = Field(pattern=r"^templates/[0-9a-f]{32}\.npy$")


class NeuralScoreConfig(Model):
    state: Literal["uncalibrated"] = "uncalibrated"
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
    calibration_status: Literal["uncalibrated"] = "uncalibrated"
    threshold: None = None
    intended: dict[str, int]
    exported: dict[str, int]
    enrollment_status: Literal["complete", "incomplete"]
    template_hashes: dict[str, str]


class WeightedNeuralScoreConfig(Model):
    state: Literal["uncalibrated"] = "uncalibrated"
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
    calibration_status: Literal["uncalibrated"] = "uncalibrated"
    threshold: None = None
    intended: dict[str, int]
    exported: dict[str, int]
    enrollment_status: Literal["complete", "incomplete"]
    template_hashes: dict[str, str]
    texture_weight: Annotated[float, Field(ge=0, le=1, allow_inf_nan=False)]


def record_models(backend):
    return (ARecord, BRecord) if backend == "nbis" else (NeuralARecord, NeuralBRecord)


def export_config(value):
    model = {1: ScoreConfig, 3: NeuralScoreConfig, 4: WeightedNeuralScoreConfig}.get(
        value.get("schema_version")
    )
    if model is None:
        raise ResourceError("Unsupported export schema")
    return model.model_validate(value)


def export_records(
    root: Path,
    slots: list[Intent],
    templates: dict[str, Path],
    identity: str,
    status: Literal["complete", "incomplete"],
    *,
    backend="nbis",
    texture_weight=None,
) -> None:
    a_model, b_model = record_models(backend)
    root.mkdir(parents=True)
    by_side = {"a": [], "b": []}
    for slot in slots:
        if slot.record_id not in templates:
            continue
        relative = f"templates/{slot.template_id}." + (
            "xyt" if backend == "nbis" else "npy"
        )
        output = checked_path(root, relative)
        output.parent.mkdir(exist_ok=True)
        shutil.copyfile(templates[slot.record_id], output)
        row = {"record_id": slot.record_id, "template_ref": relative}
        if slot.side == "a":
            row["fictional_identity"] = slot.fictional_identity
            row = a_model.model_validate(row).model_dump()
        else:
            row["fictional_service_label"] = slot.fictional_service_label
            row = b_model.model_validate(row).model_dump()
        by_side[slot.side].append(row)
    for side, rows in by_side.items():
        write_rows(root / f"{side}_records.jsonl", rows)
    hashes = {
        r["template_ref"]: digest(root / r["template_ref"])
        for rows in by_side.values()
        for r in rows
    }
    model = (
        ScoreConfig
        if backend == "nbis"
        else NeuralScoreConfig
        if texture_weight is None
        else WeightedNeuralScoreConfig
    )
    config = model(
        **({"texture_weight": texture_weight} if texture_weight is not None else {}),
        compatibility_fingerprint=identity,
        intended={side: sum(s.side == side for s in slots) for side in by_side},
        exported={side: len(rows) for side, rows in by_side.items()},
        enrollment_status=status,
        template_hashes=hashes,
    )
    atomic_json(root / "score_config.json", config.model_dump(mode="json"))
    load_export(root)


def load_export(root: Path) -> tuple[ScoreConfig, dict[str, list[TemplateRef]]]:
    """Reject extra fields/files and references before accepting a copied package."""
    try:
        config = export_config(read_json(root / "score_config.json"))
        refs = {}
        used = set()
        ids = set()
        for side, model in zip(("a", "b"), record_models(config.backend), strict=True):
            rows = [
                model.model_validate(r)
                for r in read_rows(root / f"{side}_records.jsonl")
            ]
            refs[side] = []
            for row in rows:
                if row.record_id in ids or row.template_ref in used:
                    raise ResourceError("Export repeats record IDs or templates")
                ids.add(row.record_id)
                used.add(row.template_ref)
                path = checked_path(root, row.template_ref)
                validate_template(path, config.backend)
                if digest(path) != config.template_hashes.get(row.template_ref):
                    raise ResourceError("Exported template hash mismatch")
                refs[side].append(
                    TemplateRef(
                        record_id=row.record_id,
                        path=path,
                        sha256=config.template_hashes[row.template_ref],
                        compatibility_fingerprint=config.compatibility_fingerprint,
                    )
                )
            if len(rows) != config.exported[side] or len(rows) > config.intended[side]:
                raise ResourceError("Export count mismatch")
        expected = used | {"a_records.jsonl", "b_records.jsonl", "score_config.json"}
        actual = set()
        for path in root.rglob("*"):
            if path.is_symlink() or (not path.is_dir() and not path.is_file()):
                raise ResourceError("Unsafe export entry")
            relative = path.relative_to(root).as_posix()
            if path.is_dir():
                if relative != "templates":
                    raise ResourceError("Unexpected export directory")
            else:
                if path.stat().st_nlink != 1:
                    raise ResourceError("Export must contain independent file copies")
                actual.add(relative)
        if set(config.template_hashes) != used or actual != expected:
            raise ResourceError("Unexpected export files or metadata")
        return config, refs
    except (ValidationError, OSError, ValueError, KeyError, TypeError) as exc:
        raise ResourceError("Invalid template-only export") from exc
