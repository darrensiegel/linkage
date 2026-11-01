"""Typed configuration resolution, with no CLI or workspace side effects."""

from __future__ import annotations

import math
from collections.abc import Mapping
from pathlib import Path
from typing import Annotated, Any, Literal, Self

import yaml
from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    ValidationError,
    ValidationInfo,
    field_validator,
    model_validator,
)

from fplink.errors import ConfigError

PositiveInt = Annotated[int, Field(strict=True, gt=0)]
StrictBool = Annotated[bool, Field(strict=True)]
Fraction = Annotated[float, Field(ge=0, le=1, allow_inf_nan=False)]
BackendName = Literal["nbis", "deepprint"]
Device = Literal["cpu", "cuda", "mps", "auto"]
DatasetName = Literal["fvc2002-db1-b", "nist-sd302"]


class Model(BaseModel):
    model_config = ConfigDict(extra="forbid", validate_default=True)


class DatasetConfig(Model):
    name: DatasetName = "fvc2002-db1-b"
    root: Path | None = None
    manifest: Path | None = None
    errata: Path | None = None
    inventory_scope: Literal["root", "manifest"] = "root"
    finger_position: str | None = None
    capture_types: list[str] = Field(default_factory=lambda: ["plain", "rolled"])
    a_device: str | None = None
    b_device: str | None = None


class UnionFractions(Model):
    overlap: Fraction = 0.60
    a_only: Fraction = 0.20
    b_only: Fraction = 0.20

    @model_validator(mode="after")
    def check_total(self) -> Self:
        values = (self.overlap, self.a_only, self.b_only)
        if min(values) <= 0 or not math.isclose(
            sum(values), 1, rel_tol=0, abs_tol=1e-9
        ):
            raise ValueError("union fractions must be positive and sum to one")
        return self


class Counts(Model):
    overlap: PositiveInt
    a_only: PositiveInt = 1
    b_only: PositiveInt = 1


class SmokeCounts(Model):
    calibration: Counts = Field(default_factory=lambda: Counts(overlap=2))
    test: Counts = Field(default_factory=lambda: Counts(overlap=4))


class ProtocolConfig(Model):
    seed: Annotated[int, Field(strict=True)] = 733
    mode: Literal["smoke", "main"] | None = None
    calibration_fraction: Annotated[float, Field(gt=0, lt=1, allow_inf_nan=False)] = (
        0.30
    )
    union_fractions: UnionFractions = Field(default_factory=UnionFractions)
    smoke_counts: SmokeCounts = Field(default_factory=SmokeCounts)
    require_distinct_impressions: StrictBool = True
    forbid_duplicate_hashes: StrictBool = True


class CalibrationConfig(Model):
    backend_fixed_thresholds: dict[
        BackendName, Annotated[float, Field(allow_inf_nan=False)]
    ] = Field(default_factory=dict)
    method: Literal["search_fpir", "fixed"] = "search_fpir"
    target_fpir: Fraction = 0.01
    fixed_threshold: Annotated[float, Field(allow_inf_nan=False)] | None = None

    @model_validator(mode="after")
    def check_fixed(self) -> Self:
        if (
            self.method == "fixed"
            and self.fixed_threshold is None
            and not self.backend_fixed_thresholds
        ):
            raise ValueError("fixed calibration requires fixed_threshold")
        return self


class RuntimeConfig(Model):
    inference_batch_size: PositiveInt = 8
    score_block_size: PositiveInt = 256
    worker_timeout_seconds: PositiveInt = 1800
    work_dir: Path = Path("work")
    workers: PositiveInt = 4
    device: Device = "auto"
    offline: StrictBool = False
    resume: StrictBool = False
    allow_partial: StrictBool = False


class ResourceConfig(Model):
    nbis_archive: Path | None = None
    verify_sample: StrictBool = False
    archive: Path | None = None
    fvc_url: str | None = None
    nbis_bin_dir: Path | None = None
    checkpoint: Path | None = None
    source_dir: Path | None = None

    @field_validator("fvc_url")
    @classmethod
    def check_url(cls, value: str | None) -> str | None:
        if value is not None:
            from urllib.parse import urlsplit

            parts = urlsplit(value)
            if parts.scheme not in {"http", "https"} or not parts.hostname:
                raise ValueError("fvc_url requires an HTTP(S) URL")
            if parts.username or parts.password or parts.query or parts.fragment:
                raise ValueError(
                    "fvc_url must not contain credentials, queries, or fragments"
                )
        return value


def default_backends() -> list[BackendName]:
    return ["nbis"]


class DeepPrintRecipe(Model):
    preprocessing: Literal["grayscale", "upstream-gabor"] = "upstream-gabor"
    ridge_width: Annotated[float, Field(gt=0, le=10, allow_inf_nan=False)] = 4.0
    foreground_margin: (
        Annotated[float, Field(ge=0, le=1, allow_inf_nan=False)] | None
    ) = None
    texture_weight: Fraction | None = None


class AppConfig(Model):
    deepprint: DeepPrintRecipe | None = None
    dataset: DatasetConfig = Field(default_factory=DatasetConfig)
    protocol: ProtocolConfig = Field(default_factory=ProtocolConfig)
    backends: list[BackendName] = Field(default_factory=default_backends)
    calibration: CalibrationConfig = Field(default_factory=CalibrationConfig)
    runtime: RuntimeConfig = Field(default_factory=RuntimeConfig)
    resources: ResourceConfig = Field(default_factory=ResourceConfig)

    @model_validator(mode="after")
    def check_application(self, info: ValidationInfo) -> Self:
        require_dataset = (info.context or {}).get("require_dataset", True)
        if not self.backends or len(set(self.backends)) != len(self.backends):
            raise ValueError("backends must be nonempty and unique")
        if (
            require_dataset
            and self.dataset.name == "nist-sd302"
            and not (self.dataset.root or self.dataset.manifest)
        ):
            raise ValueError(
                "dataset.root or dataset.manifest is required for nist-sd302"
            )
        if self.protocol.mode is None:
            self.protocol.mode = (
                "smoke" if self.dataset.name == "fvc2002-db1-b" else "main"
            )
        if (
            self.dataset.name == "nist-sd302"
            and self.dataset.root is None
            and self.dataset.manifest is not None
        ):
            self.dataset.inventory_scope = "manifest"
            self.dataset.root = self.dataset.manifest.expanduser().absolute().parent
        # Normalize all paths after the defaults/YAML/CLI merge, before persistence.
        for model, field, directory in (
            (self.dataset, "root", True),
            (self.dataset, "manifest", False),
            (self.dataset, "errata", False),
            (self.resources, "archive", False),
            (self.resources, "nbis_archive", False),
            (self.resources, "nbis_bin_dir", True),
            (self.resources, "checkpoint", False),
            (self.resources, "source_dir", True),
            (self.runtime, "work_dir", None),
        ):
            value = getattr(model, field)
            if value is None:
                continue
            expanded = value.expanduser()
            if field == "work_dir" and expanded.is_symlink():
                raise ValueError("runtime.work_dir must not be a symlink")
            path = expanded.resolve()
            if directory is not None and (require_dataset or model is not self.dataset):
                valid = path.is_dir() if directory else path.is_file()
                if not valid:
                    kind = "directory" if directory else "file"
                    raise ValueError(
                        f"{model.__class__.__name__}.{field} must be an existing {kind}: {path}"
                    )
            setattr(model, field, path)
        return self


class UniqueSafeLoader(yaml.SafeLoader):
    """SafeLoader with duplicate-key rejection instead of last-key-wins."""

    def construct_mapping(self, node: Any, deep: bool = False) -> dict[Any, Any]:
        if not isinstance(node, yaml.MappingNode):
            raise ConfigError("YAML mapping expected")
        result = {}
        for key_node, value_node in node.value:
            key = self.construct_object(key_node, deep=deep)
            if not isinstance(key, str):
                raise ConfigError("YAML keys must be strings")
            if key in result:
                raise ConfigError(f"Duplicate YAML key: {key}")
            result[key] = self.construct_object(value_node, deep=deep)
        return result


def merge(base: Mapping[str, Any], overlay: Mapping[str, Any]) -> dict[str, Any]:
    """Merge mappings recursively; lists/scalars replace and false remains explicit."""
    result = dict(base)
    for key, value in overlay.items():
        if isinstance(value, Mapping) and isinstance(result.get(key), Mapping):
            result[key] = merge(result[key], value)
        else:
            result[key] = value
    return result


def resolve_config(
    config_path: Path | None = None,
    overrides: Mapping[str, object] | None = None,
    *,
    require_dataset: bool = True,
    backend_defaults: list[BackendName] | None = None,
) -> AppConfig:
    """Resolve against the current directory without writing or fetching anything."""
    try:
        document: Any = {}
        if config_path is not None:
            with config_path.expanduser().open(encoding="utf-8") as stream:
                document = yaml.load(stream, Loader=UniqueSafeLoader)
            if document is None:
                document = {}
            if not isinstance(document, dict):
                raise ConfigError("Configuration must be a YAML mapping")
        # Defaults are applied by Pydantic after merging; derived defaults stay unset.
        base = {"backends": backend_defaults} if backend_defaults is not None else {}
        return AppConfig.model_validate(
            merge(merge(base, document), overrides or {}),
            context={"require_dataset": require_dataset},
        )
    except ValidationError as exc:
        messages = [
            f"{'.'.join(map(str, error['loc'])) or 'config'}: {error['msg']}"
            for error in exc.errors(include_input=False, include_url=False)
        ]
        raise ConfigError("; ".join(messages)) from exc
    except (OSError, ValueError, RuntimeError, yaml.YAMLError, RecursionError) as exc:
        # YAML errors can include input snippets; report location/type, not contents.
        if isinstance(exc, yaml.YAMLError):
            mark = getattr(exc, "problem_mark", None)
            where = f" at line {mark.line + 1}" if mark is not None else ""
            raise ConfigError(f"Invalid or unsafe YAML{where}") from exc
        raise ConfigError(f"Cannot resolve configuration: {exc}") from exc


def serialize_config(config: AppConfig) -> str:
    """Serialize effective values in a non-executable, reloadable format."""
    return yaml.safe_dump(config.model_dump(mode="json"), sort_keys=False)
