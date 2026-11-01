"""Phase 3 AC-009, AC-010, AC-011: immutable run preparation."""

from __future__ import annotations

from importlib.metadata import version
from pathlib import Path
from typing import Literal
from uuid import uuid4

from fplink.artifacts import bundle, read_json, seal, verify_files, write_rows
from fplink.config import AppConfig, Model, serialize_config
from fplink.datasets.manifest import write_inventory
from fplink.datasets.preparation import (
    inspect_dataset,
    prepare_selection,
    resolve_inventory,
)
from fplink.errors import ResourceError
from fplink.protocol.partition import load_protocol, validate_protocol
from fplink.resource_io import atomic_json, fingerprint
from fplink.resources import ResourceStore, platform_info


class RunManifest(Model):
    schema_version: Literal[1] = 1
    kind: Literal["prepared"] = "prepared"
    files: dict[str, str]
    protocol_fingerprint: str
    inventory_fingerprint: str


def prepare_run(config: AppConfig) -> dict:
    root, inventory, provenance = resolve_inventory(config)
    try:
        protocol = prepare_selection(config, root, inventory)
    except ResourceError as exc:
        inspection = inspect_dataset(config)
        raise ResourceError(
            f"{exc}; diagnostic inventory: {inspection['path']}"
        ) from exc
    context = {
        **provenance["dataset_context"],
        **protocol.settings.get("dataset_context", {}),
    }
    for key in ("inventory_scope", "manifest_selection"):
        if key in provenance["dataset_context"]:
            context[key] = provenance["dataset_context"][key]
    destination = config.runtime.work_dir / "runs" / uuid4().hex
    with bundle(destination, config.runtime.work_dir) as stage:
        write_inventory(stage, inventory)
        (stage / "config.resolved.yaml").write_text(serialize_config(config))
        atomic_json(
            stage / "resources.lock.json", ResourceStore(config.runtime.work_dir).read()
        )
        atomic_json(stage / "protocol.json", protocol.model_dump(mode="json"))
        from fplink.artifacts import checked_path
        from fplink.resource_io import digest

        for name, attachment in provenance.get("private_attachments", {}).items():
            original = Path(attachment["path"])
            target = checked_path(stage / "private/source-evidence", name)
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(original.read_bytes())
            if (
                digest(target) != attachment["sha256"]
                or digest(original) != attachment["sha256"]
            ):
                raise ResourceError("Source evidence changed during preparation")
        atomic_json(
            stage / "private" / "source.json",
            {
                "schema_version": 1,
                "root": str(root),
                "provenance": provenance,
                "platform": platform_info(),
                "package_version": version("fplink"),
                "scope": context["limitations"],
                "dataset_context": context,
            },
        )
        write_rows(
            stage / "private" / "enrollment_manifest.jsonl",
            [slot.model_dump(mode="json") for slot in protocol.slots],
        )
        write_rows(
            stage / "private" / "truth.jsonl",
            [
                {
                    "record_id": s.record_id,
                    "split": s.split,
                    "side": s.side,
                    "finger_id": s.capture.finger_id,
                    "subject_group_id": s.capture.subject_group_id,
                    "subject_id": s.capture.subject_id,
                    "membership": s.membership,
                }
                for s in protocol.slots
            ],
        )
        seal(
            stage,
            "run.json",
            kind="prepared",
            protocol_fingerprint=fingerprint(protocol.model_dump(mode="json")),
            inventory_fingerprint=inventory.identity,
        )
    return {
        "run_dir": str(destination),
        "counts": protocol.counts,
        "successful": True,
        "status": "prepared",
    }


def load_run(run_dir: Path):
    from pydantic import ValidationError

    from fplink.resource_io import safe_path

    try:
        # Reject symlink components before resolving externally supplied run paths.
        safe_path(Path(run_dir.anchor), run_dir.absolute())
        run = RunManifest.model_validate(read_json(run_dir / "run.json"))
        verify_files(run_dir, run.files)
        protocol = load_protocol(read_json(run_dir / "protocol.json"))
        validate_protocol(protocol)
        if fingerprint(protocol.model_dump(mode="json")) != run.protocol_fingerprint:
            raise ResourceError("Protocol fingerprint changed; use a new run")
        return run, protocol
    except (ValidationError, OSError, ValueError) as exc:
        raise ResourceError(
            "Invalid prepared run; preserve it and prepare a new run"
        ) from exc


class ExtractionOverrides(Model):
    offline: bool | None = None
    resume: bool | None = None
    workers: int | None = None
    device: str | None = None
    inference_batch_size: int | None = None
    score_block_size: int | None = None
    worker_timeout_seconds: int | None = None


class EnrollmentManifest(Model):
    schema_version: Literal[1] = 1
    status: Literal["complete", "incomplete"]
    backend_fingerprint: str
    backend_record: str
    counts: dict
    files: dict[str, str]


class NeuralEnrollmentManifest(Model):
    schema_version: Literal[2] = 2
    backend: Literal["deepprint"] = "deepprint"
    status: Literal["complete", "incomplete"]
    backend_fingerprint: str
    backend_record: str
    counts: dict
    files: dict[str, str]


def enrollment_manifest(value):
    model = (
        EnrollmentManifest
        if value.get("schema_version") == 1
        else NeuralEnrollmentManifest
    )
    return model.model_validate(value)


def backend_for(config: AppConfig):
    from fplink.backends.registry import enrollment_backend

    return enrollment_backend(config.backends[0], config)


def extract_run(
    run_dir: Path, overrides: ExtractionOverrides | None = None, *, backend="nbis"
) -> dict:
    """AC-012..015, AC-018..023: attempt frozen slots, preserving every failure."""
    import os
    import shutil
    import time
    from concurrent.futures import ThreadPoolExecutor

    from pydantic import ValidationError

    from fplink.artifacts import checked_path, guard
    from fplink.backends.base import CaptureInput, ExtractionResult
    from fplink.backends.deepprint_production import DeepPrintBackend
    from fplink.backends.enrollment_cache import extract_cached
    from fplink.backends.nbis import NbisBackend
    from fplink.config import resolve_config
    from fplink.datasets.preparation import validate_phase
    from fplink.protocol.export import export_records
    from fplink.resource_io import manifest, redact, safe_path

    run_dir = run_dir.absolute()
    load_run(run_dir)
    overrides = overrides or ExtractionOverrides()
    config = resolve_config(
        run_dir / "config.resolved.yaml",
        {"runtime": overrides.model_dump(exclude_none=True), "backends": [backend]},
        require_dataset=False,
    )
    validate_phase(config)
    from fplink.datasets.preparation import verify_source_snapshot

    marker = checked_path(run_dir, f"enrollment.{backend}.json")
    verify_source_snapshot(run_dir, config, metadata_only=not marker.exists())
    if marker.exists():
        if not config.runtime.resume:
            raise ResourceError(
                "Enrollment already published; use --resume for readback or prepare a new run"
            )
        try:
            saved = enrollment_manifest(read_json(marker))
            verify_files(run_dir, saved.files)
            record = read_json(checked_path(run_dir, saved.backend_record))
            current = (
                NbisBackend(Path(record["paths"]["bin"]))
                if backend == "nbis"
                else DeepPrintBackend(record, config.runtime)
            ).fingerprint()["identity"]
            if current != saved.backend_fingerprint:
                raise ResourceError("NBIS tools changed; prepare a new run")
            # Resume never retries failures or silently succeeds on stale raw inputs.
            _, frozen = load_run(run_dir)
            source = Path(read_json(run_dir / "private/source.json")["root"])
            from fplink.resource_io import digest

            for slot in frozen.slots:
                if (
                    digest(checked_path(source, slot.capture.relative_path))
                    != slot.capture.source_sha256
                ):
                    raise ResourceError("Source changed; prepare a new run")
            return {
                "run_dir": str(run_dir),
                "status": saved.status,
                "counts": saved.counts,
                "successful": saved.status == "complete",
                "action": "reused",
            }
        except (ValidationError, OSError, ValueError, KeyError, TypeError) as exc:
            raise ResourceError(
                "Published enrollment is invalid; prepare a new run"
            ) from exc
    if (
        run_dir
        / (
            "enrollment.started.json"
            if backend == "nbis"
            else f"enrollment.{backend}.started.json"
        )
    ).exists():
        raise ResourceError(
            "Interrupted enrollment exists; preserve it and prepare a new run"
        )
    with guard(
        run_dir
        / (".enrollment.guard" if backend == "nbis" else f".enrollment.{backend}.guard")
    ):
        # Another writer may have finished after the optimistic checks above.
        if marker.exists():
            raise ResourceError(
                "Enrollment already published; rerun with --resume for readback"
            )
        if (
            run_dir
            / (
                "enrollment.started.json"
                if backend == "nbis"
                else f"enrollment.{backend}.started.json"
            )
        ).exists():
            raise ResourceError("Interrupted enrollment exists; prepare a new run")
        _, protocol = load_run(run_dir)
        provider, record = backend_for(config)
        identity = provider.fingerprint()["identity"]
        attempt = uuid4().hex
        atomic_json(
            run_dir
            / (
                "enrollment.started.json"
                if backend == "nbis"
                else f"enrollment.{backend}.started.json"
            ),
            {
                "schema_version": 1,
                "attempt_id": attempt,
                "backend_fingerprint": identity,
            },
        )
        stage = safe_path(run_dir, run_dir / (".enrollment-stage-" + attempt))
        stage.mkdir()
        private = stage / f"private/enrollment/{backend}" / attempt
        private.mkdir(parents=True)
        atomic_json(
            private / "request.json",
            {
                "schema_version": 1,
                "runtime": config.runtime.model_dump(mode="json"),
                "overrides": overrides.model_dump(exclude_none=True),
            },
        )
        atomic_json(private / "backend.json", record)
        root = Path(read_json(run_dir / "private/source.json")["root"])
        started = time.monotonic()

        def enroll(slot):
            try:
                sample = CaptureInput(
                    path=checked_path(root, slot.capture.relative_path),
                    capture=slot.capture,
                )
                return extract_cached(
                    provider,
                    sample,
                    config.runtime.work_dir / f"cache/enrollment/{backend}",
                    private / "diagnostics" / slot.record_id,
                    identity,
                )
            except (ResourceError, OSError, ValueError) as exc:
                return ExtractionResult(
                    status="failed",
                    source_sha256=slot.capture.source_sha256,
                    backend_fingerprint=identity,
                    error_code=redact(str(exc)),
                ), None

        if backend == "deepprint":
            attempts = provider.extract_slots(
                protocol.slots,
                root,
                private,
                config.runtime.work_dir / "cache/enrollment/deepprint",
                identity,
            )
        else:
            with ThreadPoolExecutor(max_workers=config.runtime.workers) as executor:
                attempts = list(executor.map(enroll, protocol.slots))
        if provider.fingerprint()["identity"] != identity:
            raise ResourceError(
                "NBIS changed during enrollment; preserve diagnostics and prepare a new run"
            )
        rows = []
        templates = {}
        for slot, (result, template) in zip(protocol.slots, attempts, strict=True):
            if template is not None:
                templates[slot.record_id] = template
            rows.append(
                {
                    "record_id": slot.record_id,
                    "split": slot.split,
                    "side": slot.side,
                    **result.model_dump(mode="json"),
                }
            )
        status: Literal["complete", "incomplete"] = (
            "complete" if all(r["status"] == "success" for r in rows) else "incomplete"
        )
        counts = {
            split: {
                side: {
                    "intended": sum(
                        s.split == split and s.side == side for s in protocol.slots
                    ),
                    "successful": sum(
                        r["split"] == split
                        and r["side"] == side
                        and r["status"] == "success"
                        for r in rows
                    ),
                    "failed": sum(
                        r["split"] == split
                        and r["side"] == side
                        and r["status"] == "failed"
                        for r in rows
                    ),
                }
                for side in ("a", "b")
            }
            for split in ("calibration", "test")
        }
        write_rows(private / "results.jsonl", rows)
        write_rows(
            private / "failures.jsonl", [r for r in rows if r["status"] == "failed"]
        )
        atomic_json(
            private / "timings.json",
            {
                "schema_version": 1,
                "elapsed_seconds": time.monotonic() - started,
                "workers": config.runtime.workers,
                "cache_hits": sum(result.cached for result, _ in attempts),
                "template_bytes": sum(result.template_bytes for result, _ in attempts),
                "platform": platform_info(),
                **(
                    {"neural_worker": read_json(private / "worker-timings.json")}
                    if backend == "deepprint"
                    else {}
                ),
            },
        )
        export_records(
            stage / f"attack/{backend}",
            [s for s in protocol.slots if s.split == "test"],
            templates,
            identity,
            status,
            **(
                {
                    "backend": backend,
                    "texture_weight": config.deepprint.texture_weight
                    if config.deepprint is not None
                    else None,
                }
                if backend != "nbis"
                else {}
            ),
        )
        export_records(
            private / "calibration",
            [s for s in protocol.slots if s.split == "calibration"],
            templates,
            identity,
            status,
            **(
                {
                    "backend": backend,
                    "texture_weight": config.deepprint.texture_weight
                    if config.deepprint is not None
                    else None,
                }
                if backend != "nbis"
                else {}
            ),
        )
        files = manifest(stage)
        for relative in [
            f"private/enrollment/{backend}/{attempt}",
            f"attack/{backend}",
        ]:
            target = checked_path(run_dir, relative)
            if target.exists():
                raise ResourceError("Enrollment output collision; prepare a new run")
            target.parent.mkdir(parents=True, exist_ok=True)
            os.rename(stage / relative, target)
        shutil.rmtree(stage)
        from fplink.resource_io import digest

        files[
            (
                "enrollment.started.json"
                if backend == "nbis"
                else f"enrollment.{backend}.started.json"
            )
        ] = digest(
            run_dir
            / (
                "enrollment.started.json"
                if backend == "nbis"
                else f"enrollment.{backend}.started.json"
            )
        )
        saved = (EnrollmentManifest if backend == "nbis" else NeuralEnrollmentManifest)(
            status=status,
            backend_fingerprint=identity,
            backend_record=f"private/enrollment/{backend}/{attempt}/backend.json",
            counts=counts,
            files=files,
        )
        atomic_json(marker, saved.model_dump(mode="json"))
        return {
            "run_dir": str(run_dir),
            "status": status,
            "counts": counts,
            "successful": status == "complete",
            "action": "enrolled",
        }
