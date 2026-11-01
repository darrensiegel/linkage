"""Resource operations/catalog and backend-independent command orchestration."""

from __future__ import annotations

import json
import platform
import re
import uuid
from contextlib import contextmanager
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Literal

from pydantic import BaseModel, Field

from fplink.config import AppConfig, serialize_config
from fplink.errors import ConfigError, ResourceBlocked, ResourceError
from fplink.resource_io import (
    atomic_json,
    digest,
    fingerprint,
    manifest,
    redact,
    safe_path,
)
from fplink.workspace import DIRECTORIES


def definitions() -> dict[str, Any]:
    return json.loads(Path(__file__).with_name("resource_definitions.json").read_text())


def timestamp() -> str:
    return datetime.now(UTC).isoformat()


class ResourceResult(BaseModel):
    resource: str
    state: Literal["missing", "invalid", "installed", "sample_verified", "blocked"]
    action: str = "checked"
    paths: dict[str, str] = Field(default_factory=dict)
    fingerprint: str | None = None
    reason: str | None = None
    remedy: str | None = None


class BootstrapResult(BaseModel):
    status: Literal["success", "partial", "failed"]
    outcomes: list[ResourceResult]
    successful: bool


class ResourceStore:
    def __init__(self, work: Path):
        self.work = work
        self.catalog_path = safe_path(work, work / "resources.lock.json")
        self.operation_dir: Path | None = None
        self.updated_keys: set[str] = set()

    @property
    def operation_path(self) -> Path:
        if self.operation_dir is None:
            raise ResourceError("No active resource operation")
        return self.operation_dir

    def read(self) -> dict[str, Any]:
        if not self.catalog_path.exists():
            return {"version": 1, "resources": {}, "blockers": {}}
        try:
            data = json.loads(self.catalog_path.read_text())
            if (
                data.get("version") != 1
                or not isinstance(data.get("resources"), dict)
                or not isinstance(data.get("blockers"), dict)
            ):
                raise ValueError("unsupported catalog")
            for key, record in data["resources"].items():
                if (
                    not isinstance(key, str)
                    or not isinstance(record, dict)
                    or record.get("resource") != key
                ):
                    raise ValueError("invalid resource record")
                paths, manifests = record.get("paths"), record.get("manifests")
                if (
                    not isinstance(paths, dict)
                    or not paths
                    or not isinstance(manifests, dict)
                    or set(paths) != set(manifests)
                ):
                    raise ValueError("invalid resource paths")
                if (
                    not isinstance(record.get("fingerprint"), str)
                    or not re.fullmatch(r"[0-9a-f]{64}", record["fingerprint"])
                    or type(record.get("external")) is not bool
                ):
                    raise ValueError("invalid resource identity")
                for name, value in paths.items():
                    if (
                        not isinstance(name, str)
                        or not isinstance(value, str)
                        or not Path(value).is_absolute()
                        or not isinstance(manifests[name], dict)
                        or not manifests[name]
                    ):
                        raise ValueError("invalid resource manifest")
                    if not all(
                        isinstance(relative, str)
                        and isinstance(sha, str)
                        and re.fullmatch(r"[0-9a-f]{64}", sha)
                        for relative, sha in manifests[name].items()
                    ):
                        raise ValueError("invalid resource digest")
                required_paths = {
                    "fvc": {"root"},
                    "nbis": {"bin"},
                    "deepprint": {"source", "checkpoint", "environment_lock"},
                }.get(key, set())
                if not required_paths.issubset(paths):
                    raise ValueError("missing backend resource paths")
                if key == "deepprint" and not all(
                    isinstance(record.get(field), str)
                    for field in (
                        "worker_python",
                        "worker_sha256",
                        "worker_lock_sha256",
                        "environment_inventory",
                        "checkpoint_sha256",
                    )
                ):
                    raise ValueError("missing worker identity")
                if record.get("evidence") is not None and not isinstance(
                    record["evidence"], dict
                ):
                    raise ValueError("invalid sample evidence")
            if not all(
                isinstance(item, dict) and isinstance(item.get("reason"), str)
                for item in data["blockers"].values()
            ):
                raise ValueError("invalid blockers")
            return data
        except (OSError, ValueError, TypeError, AttributeError) as exc:
            raise ResourceError(
                "Resource catalog is unreadable/invalid; preserve it and choose a fresh workspace or restore a valid copy"
            ) from exc

    def cached(self, key: str) -> dict[str, Any] | None:
        record = self.read()["resources"].get(key)
        if record is None:
            return None
        try:
            for name, value in record["paths"].items():
                path = Path(value)
                if not path.is_absolute():
                    return None
                if path.is_relative_to(self.work):
                    safe_path(self.work, path)
                    if path.relative_to(self.work).parts[0] not in {*DIRECTORIES}:
                        return None
                elif not record.get("external", False):
                    return None
                if manifest(path) != record["manifests"].get(name):
                    return None
            if not record["paths"]:
                return None
        except (OSError, ResourceError, TypeError, ValueError):
            return None
        return record

    def save(
        self,
        key: str,
        paths: dict[str, Path],
        *,
        external: bool = False,
        **metadata: Any,
    ) -> dict[str, Any]:
        if self.operation_dir is None:
            raise ResourceError("Catalog updates require an active resource operation")
        record = {
            "resource": key,
            "paths": {name: str(path) for name, path in paths.items()},
            "manifests": {name: manifest(path) for name, path in paths.items()},
            "external": external,
            "recorded_at": timestamp(),
            **metadata,
        }
        record["fingerprint"] = fingerprint(
            {
                k: v
                for k, v in record.items()
                if k not in {"recorded_at", "fingerprint", "evidence"}
            }
        )
        data = self.read()
        data["resources"][key] = record
        data["blockers"].pop(key, None)
        atomic_json(self.catalog_path, record_safe(data))
        self.updated_keys.add(key)
        return record

    def block(self, key: str, reason: str) -> None:
        data = self.read()
        data["blockers"][key] = {"reason": redact(reason), "time": timestamp()}
        atomic_json(self.catalog_path, data)

    def result(
        self, record: dict[str, Any], action: str | None = None
    ) -> ResourceResult:
        if action is None:
            action = "reused"
            if record["resource"] in self.updated_keys:
                origin = record.get("origin", "")
                action = (
                    "imported"
                    if origin.startswith("local")
                    else "downloaded"
                    if origin == "download"
                    else "prepared"
                )
        return ResourceResult(
            resource=record["resource"],
            state="installed",
            action=action,
            paths=record["paths"],
            fingerprint=record["fingerprint"],
        )

    def destination(self, kind: str, key: str) -> Path:
        path = safe_path(self.work, self.work / kind / key / uuid.uuid4().hex)
        path.parent.mkdir(parents=True, exist_ok=True)
        return path

    @contextmanager
    def operation(self, config: AppConfig, command: str):
        self.read()  # reject malformed history before any writes
        self.updated_keys.clear()
        guard = safe_path(self.work, self.work / ".resources.guard")
        try:
            self.preflight(
                config,
                dataset_inputs=command != "bootstrap" or config.resources.verify_sample,
            )
            self.work.mkdir(parents=True, exist_ok=True)
            guard.mkdir()
        except FileExistsError as exc:
            raise ResourceError(
                "Another resource operation or stale .resources.guard exists; confirm no operation is active before removing it"
            ) from exc
        except OSError as exc:
            raise ResourceError(
                f"Cannot prepare resource workspace: {redact(str(exc))}"
            ) from exc
        try:
            for name in DIRECTORIES:
                (self.work / name).mkdir(exist_ok=True)
            operations = safe_path(self.work, self.work / "downloads" / "operations")
            operations.mkdir(exist_ok=True)
            self.operation_dir = operations / uuid.uuid4().hex
            self.operation_dir.mkdir()
            (self.operation_dir / "config.resolved.yaml").write_text(
                serialize_config(config)
            )
            atomic_json(
                self.operation_dir / "request.json",
                {"command": command, "time": timestamp()},
            )
            yield self
        except Exception as exc:
            if self.operation_dir is not None:
                try:
                    atomic_json(
                        self.operation_dir / "outcome.json",
                        {"status": "failed", "reason": redact(str(exc))},
                    )
                except (OSError, ResourceError):
                    pass  # Preserve the original failure if even diagnostics cannot be written.
            if isinstance(exc, OSError):
                raise ResourceError(
                    f"Resource filesystem operation failed: {redact(str(exc))}"
                ) from exc
            raise
        finally:
            self.operation_dir = None
            try:
                guard.rmdir()
            except OSError as exc:
                raise ResourceError(
                    "Cannot remove .resources.guard; check active operations before manual recovery"
                ) from exc

    def preflight(self, config: AppConfig, *, dataset_inputs: bool = True) -> None:
        for path in [
            self.work,
            *(self.work / name for name in DIRECTORIES),
            self.work / "downloads" / "operations",
        ]:
            safe_path(self.work, path)
            if path.exists() and not path.is_dir():
                raise ResourceError(f"Workspace directory collides with a file: {path}")
        inputs = [
            config.resources.nbis_archive,
            config.resources.nbis_bin_dir,
            config.resources.source_dir,
            config.resources.checkpoint,
        ]
        if dataset_inputs:
            inputs.extend(
                [
                    config.dataset.root,
                    config.dataset.manifest,
                    config.dataset.errata,
                    config.resources.archive,
                ]
            )
        for path in inputs:
            if path is None:
                continue
            if path.is_dir() and self.work.is_relative_to(path):
                raise ResourceError(
                    "Workspace is inside an input directory; choose another workspace"
                )
            if path.is_relative_to(self.work):
                known = any(
                    path == Path(value) and self.cached(key) is not None
                    for key, record in self.read()["resources"].items()
                    for value in record["paths"].values()
                )
                if not known:
                    raise ResourceError(
                        "Input inside workspace is not a validated managed asset; import from outside the workspace"
                    )


def record_safe(value: Any) -> Any:
    if isinstance(value, str):
        return redact(value)
    if isinstance(value, dict):
        return {key: record_safe(item) for key, item in value.items()}
    if isinstance(value, list):
        return [record_safe(item) for item in value]
    return value


def platform_info() -> dict[str, str]:
    return {
        "system": platform.system(),
        "machine": platform.machine(),
        "python": platform.python_version(),
    }


def summarize(
    outcomes: list[ResourceResult], *, allow_partial: bool, verify: bool = False
) -> BootstrapResult:
    success_states = {"sample_verified"} if verify else {"installed", "sample_verified"}
    successes = sum(result.state in success_states for result in outcomes)
    status = (
        "success"
        if successes == len(outcomes)
        else "partial"
        if successes
        else "failed"
    )
    return BootstrapResult(
        status=status,
        outcomes=outcomes,
        successful=bool(successes) and (status == "success" or allow_partial),
    )


def fetch_fvc(config: AppConfig) -> ResourceResult:
    from fplink.datasets.fvc import fetch

    if config.dataset.name != "fvc2002-db1-b":
        raise ResourceError(
            "NIST SD302 must be obtained separately; datasets fetch never downloads restricted data"
        )
    check_fvc_sources(config)
    store = ResourceStore(config.runtime.work_dir)
    with store.operation(config, "datasets fetch"):
        record = fetch(config, store)
        result = store.result(record)
        atomic_json(store.operation_path / "outcome.json", result.model_dump())
        return result


def check_fvc_sources(config: AppConfig) -> None:
    if (
        sum(
            value is not None
            for value in (
                config.dataset.root,
                config.resources.archive,
                config.resources.fvc_url,
            )
        )
        > 1
    ):
        raise ConfigError("Choose one FVC source: dataset root, archive, or URL")


def bootstrap(config: AppConfig) -> BootstrapResult:
    from fplink.backends import deepprint, nbis
    from fplink.datasets.fvc import fetch

    if config.resources.verify_sample:
        check_fvc_sources(config)
        if config.dataset.name != "fvc2002-db1-b":
            raise ConfigError(
                "Sample verification requires public FVC DB1_B; NIST is deferred"
            )
    if config.resources.nbis_archive and config.resources.nbis_bin_dir:
        raise ConfigError("Choose --nbis-archive or --nbis-bin-dir, not both")
    store = ResourceStore(config.runtime.work_dir)
    outcomes = []
    with store.operation(config, "bootstrap"):
        for name in config.backends:
            adapter = nbis if name == "nbis" else deepprint
            try:
                record = adapter.prepare(config, store)
                if name == "deepprint" and config.deepprint is not None:
                    from fplink.backends.deepprint_research import prepare_environment

                    prepare_environment(config, record, store)
                result = store.result(record)
                if config.resources.verify_sample:
                    dataset = fetch(config, store)
                    if evidence_current(config, store, record):
                        result.state = "sample_verified"
                        result.action = "reused"
                    else:
                        evidence = adapter.verify(config, store, record, dataset)
                        record = store.save(
                            name,
                            {k: Path(v) for k, v in record["paths"].items()},
                            external=record["external"],
                            **{
                                k: v
                                for k, v in record.items()
                                if k
                                not in {
                                    "resource",
                                    "paths",
                                    "manifests",
                                    "external",
                                    "fingerprint",
                                    "recorded_at",
                                    "evidence",
                                }
                            },
                            evidence=evidence,
                        )
                        result = store.result(record, "verified")
                        result.state = "sample_verified"
                outcomes.append(result)
            except (ResourceError, OSError) as exc:
                reason = redact(str(exc))
                store.block(name, reason)
                outcomes.append(
                    ResourceResult(
                        resource=name,
                        state="blocked"
                        if isinstance(exc, ResourceBlocked)
                        else "invalid",
                        reason=reason,
                        remedy="Inspect operation logs and use the documented local asset override",
                    )
                )
        result = summarize(
            outcomes,
            allow_partial=config.runtime.allow_partial,
            verify=config.resources.verify_sample,
        )
        atomic_json(store.operation_path / "outcome.json", result.model_dump())
        return result


def inspect_backends(config: AppConfig) -> BootstrapResult:
    from fplink.backends import deepprint, nbis

    store = ResourceStore(config.runtime.work_dir)
    outcomes = []
    for name in config.backends:
        adapter = nbis if name == "nbis" else deepprint
        try:
            record = store.cached(name)
            if name == "nbis" and config.resources.nbis_bin_dir is not None:
                selected = adapter.inspect_local(config)
                assert selected is not None
                if record is None or selected["paths"].get("bin") != record[
                    "paths"
                ].get("bin"):
                    record = selected
            if name == "deepprint":
                deepprint.inspect_local(config)
                if (
                    record
                    and config.resources.source_dir is not None
                    and manifest(config.resources.source_dir)
                    != record["manifests"]["source"]
                ):
                    raise ResourceError(
                        "Selected source does not match the installed worker"
                    )
                if (
                    record
                    and config.resources.checkpoint is not None
                    and digest(config.resources.checkpoint)
                    != record["checkpoint_sha256"]
                ):
                    raise ResourceError(
                        "Selected checkpoint does not match the installed worker"
                    )
            if record is None:
                # Explicit local overrides are inspected without registering/writing.
                record = adapter.inspect_local(config)
            if record is None:
                raw = store.read()["resources"].get(name)
                blocker = store.read()["blockers"].get(name)
                state = "invalid" if raw else "blocked" if blocker else "missing"
                outcomes.append(
                    ResourceResult(
                        resource=name,
                        state=state,
                        reason=blocker["reason"]
                        if blocker
                        else "No valid installation",
                        remedy="Run bootstrap or supply validated local assets",
                    )
                )
                continue
            if config.runtime.device not in {"auto", "cpu"}:
                raise ResourceBlocked(
                    f"{name}: only CPU readiness is verified; requested {config.runtime.device} is unsupported by this phase"
                )
            adapter.check(record)
            result = store.result(record, "checked")
            if evidence_current(config, store, record):
                result.state = "sample_verified"
            elif record.get("evidence"):
                result.reason = (
                    "Installed; prior sample evidence is stale or unavailable"
                )
            outcomes.append(result)
        except (ResourceError, OSError, KeyError, ValueError, TypeError) as exc:
            outcomes.append(
                ResourceResult(
                    resource=name,
                    state="blocked" if isinstance(exc, ResourceBlocked) else "invalid",
                    reason=redact(str(exc)),
                    remedy="Run bootstrap with a valid local override",
                )
            )
    return summarize(
        outcomes, allow_partial=False, verify=config.resources.verify_sample
    )


def evidence_current(
    config: AppConfig, store: ResourceStore, record: dict[str, Any]
) -> bool:
    evidence = record.get("evidence")
    if not evidence:
        return False
    try:
        dataset = store.cached("fvc")
        return bool(
            dataset
            and evidence.get("backend_fingerprint") == record["fingerprint"]
            and evidence.get("dataset_fingerprint") == dataset["fingerprint"]
            and evidence.get("device") == config.runtime.device
            and evidence.get("workers") == config.runtime.workers
            and evidence.get("artifact_manifest")
            == manifest(Path(evidence["output_dir"]))
        )
    except (OSError, ResourceError, KeyError, TypeError, ValueError):
        return False
