"""Pinned public DeepPrint assets and isolated CPU feasibility worker."""

from __future__ import annotations

import json
import os
import platform
import shutil
import sys
import zipfile
from pathlib import Path
from typing import Any

from fplink.config import AppConfig
from fplink.datasets.fvc import samples
from fplink.errors import ResourceBlocked, ResourceError
from fplink.resource_io import (
    atomic_json,
    digest,
    download,
    extract_archive,
    manifest,
    reject_html,
    run_checked,
)

WORKER = Path(__file__).resolve().parents[1] / "workers" / "deepprint_worker.py"
LOCK = WORKER.with_name("deepprint-requirements.txt")
CPU_INDEX = "https://download.pytorch.org/whl/cpu"


def validate_source(source: Path) -> None:
    from fplink.resources import definitions

    expected = definitions()["deepprint"]["source_files"]
    for relative, sha in expected.items():
        path = source / relative
        if not path.is_file() or path.is_symlink() or digest(path) != sha:
            raise ResourceError(
                "DeepPrint source differs from pinned inspected revision; import the matching source archive"
            )


def validate_checkpoint(path: Path) -> None:
    from fplink.resources import definitions

    reject_html(path)
    if digest(path) != definitions()["deepprint"]["checkpoint_sha256"]:
        raise ResourceError(
            "Checkpoint differs from the inspected public release; no arbitrary pickle/checkpoint loading is supported"
        )
    if not zipfile.is_zipfile(path):
        raise ResourceError("Expected the inspected PyTorch ZIP checkpoint")


def environment_inventory(python: str) -> str:
    return run_checked(
        [
            python,
            "-I",
            "-B",
            "-c",
            "import importlib.metadata,json; print(json.dumps(sorted((d.metadata['Name'].lower(),d.version) for d in importlib.metadata.distributions())))",
        ],
        timeout=30,
    ).strip()


def check(record: dict[str, Any]) -> None:
    from fplink.resources import definitions

    definition = definitions()["deepprint"]
    if (
        record.get("revision") != definition["revision"]
        or record.get("checkpoint_sha256") != definition["checkpoint_sha256"]
    ):
        raise ResourceError("DeepPrint resource definition changed; bootstrap again")
    validate_source(Path(record["paths"]["source"]))
    if record.get("worker_lock_sha256") != digest(LOCK) or record.get(
        "worker_sha256"
    ) != digest(WORKER):
        raise ResourceError("DeepPrint worker/lock changed; bootstrap again")
    if environment_inventory(record["worker_python"]) != record.get(
        "environment_inventory"
    ):
        raise ResourceError("DeepPrint environment changed; bootstrap again")


def inspect_local(config: AppConfig) -> dict[str, Any] | None:
    # Source+checkpoint alone are not an installed/verified inference environment.
    if config.resources.source_dir is not None:
        validate_source(config.resources.source_dir)
    if config.resources.checkpoint is not None:
        validate_checkpoint(config.resources.checkpoint)
    return None


def prepare(config: AppConfig, store) -> dict[str, Any]:
    from fplink.resources import definitions, platform_info

    definition = definitions()["deepprint"]
    cached = store.cached("deepprint")
    if (
        cached
        and cached.get("revision") == definition["revision"]
        and cached.get("checkpoint_sha256") == definition["checkpoint_sha256"]
        and cached.get("worker_lock_sha256") == digest(LOCK)
    ):
        validate_source(Path(cached["paths"]["source"]))
        source_matches = (
            config.resources.source_dir is None
            or manifest(config.resources.source_dir) == cached["manifests"]["source"]
        )
        checkpoint_matches = (
            config.resources.checkpoint is None
            or digest(config.resources.checkpoint) == cached["checkpoint_sha256"]
        )
        if source_matches and checkpoint_matches:
            if cached.get("worker_sha256") == digest(WORKER):
                check(cached)
                return cached
            refreshed: dict[str, Any] = {**cached, "worker_sha256": digest(WORKER)}
            check(refreshed)
            metadata = {
                key: value
                for key, value in refreshed.items()
                if key
                not in {
                    "resource",
                    "paths",
                    "manifests",
                    "fingerprint",
                    "recorded_at",
                    "external",
                    "evidence",
                }
            }
            return store.save(
                "deepprint",
                {key: Path(value) for key, value in refreshed["paths"].items()},
                external=refreshed["external"],
                **metadata,
            )
    if platform.system() != "Linux" or platform.machine() not in {"x86_64", "AMD64"}:
        raise ResourceBlocked(
            "The pinned DeepPrint CPU worker is verified on Linux x86-64 only; use that environment. Native macOS/ARM/CUDA/MPS remain unverified"
        )
    if config.runtime.device not in {"cpu", "auto"}:
        raise ResourceBlocked(
            "DeepPrint CPU lock supports --device cpu|auto only; CUDA/MPS remain unverified"
        )
    uv = shutil.which("uv") or os.environ.get("UV")
    if uv is None:
        raise ResourceBlocked("uv is required for the isolated worker environment")
    source = store.destination("downloads", "deepprint-source")
    if config.resources.source_dir:
        validate_source(config.resources.source_dir)
        shutil.copytree(
            config.resources.source_dir,
            source,
            ignore=shutil.ignore_patterns(".git", "__pycache__"),
        )
    else:
        archive = store.operation_path / "deepprint-source.zip"
        download(definition["url"], archive, offline=config.runtime.offline)
        if digest(archive) != definition["sha256"]:
            raise ResourceError("DeepPrint source archive differs from pinned revision")
        expanded = store.operation_path / "deepprint-source"
        extract_archive(archive, expanded)
        extracted = expanded / (
            "fixed-length-fingerprint-extractors-" + definition["revision"]
        )
        shutil.copytree(extracted, source)
    validate_source(source)
    checkpoint = store.destination("downloads", "deepprint-weights")
    if config.resources.checkpoint:
        validate_checkpoint(config.resources.checkpoint)
        shutil.copyfile(config.resources.checkpoint, checkpoint)
    else:
        download(
            definition["checkpoint_url"], checkpoint, offline=config.runtime.offline
        )
    validate_checkpoint(checkpoint)
    environment = store.destination("environments", "deepprint")
    log = store.operation_path / "build-deepprint.log"
    run_checked(
        [uv, "venv", "--python", sys.executable, str(environment)], timeout=120, log=log
    )
    python = environment / "bin" / "python"
    args = [
        uv,
        "pip",
        "sync",
        "--python",
        str(python),
        "--require-hashes",
        "--index-url",
        CPU_INDEX,
        str(LOCK),
    ]
    if config.runtime.offline:
        args.append("--offline")
    run_checked(args, timeout=1800, log=log)
    lock_copy = environment / "requirements.lock.txt"
    shutil.copyfile(LOCK, lock_copy)
    return store.save(
        "deepprint",
        {"source": source, "checkpoint": checkpoint, "environment_lock": lock_copy},
        revision=definition["revision"],
        source_url=definition["url"],
        checkpoint_reference=definition["checkpoint_reference"],
        checkpoint_sha256=digest(checkpoint),
        hash_authentication="observed public assets, not publisher authentication",
        worker_python=str(python),
        worker_lock_sha256=digest(LOCK),
        worker_sha256=digest(WORKER),
        environment_inventory=environment_inventory(str(python)),
        platform=platform_info(),
        build_log=str(log),
        environment_commands=[
            [uv, "venv", "--python", sys.executable, str(environment)],
            args,
        ],
    )


def verify(
    config: AppConfig, store, backend: dict[str, Any], dataset: dict[str, Any]
) -> dict[str, Any]:
    from fplink.resources import platform_info

    check(backend)
    output = store.destination("cache", "feasibility/deepprint")
    output.mkdir()
    inputs = samples(dataset)
    job = {
        "source_dir": backend["paths"]["source"],
        "checkpoint": backend["paths"]["checkpoint"],
        "inputs": [str(path) for path in inputs],
        "output_dir": str(output),
        "device": config.runtime.device,
        "workers": config.runtime.workers,
    }
    atomic_json(output / "job.json", job)
    command = [
        backend["worker_python"],
        "-I",
        "-B",
        str(WORKER),
        str(output / "job.json"),
    ]
    run_checked(
        command,
        cwd=output,
        timeout=600,
        log=store.operation_path / "sample-deepprint.log",
    )
    try:
        result = json.loads((output / "worker-result.json").read_text())
        if (
            not isinstance(result, dict)
            or result.get("dimension") != 512
            or result.get("dtype") != "float32"
        ):
            raise ValueError("Invalid worker output schema")
    except (OSError, ValueError) as exc:
        raise ResourceError("DeepPrint worker returned malformed output") from exc
    evidence = {
        **result,
        "input_sha256": [digest(path) for path in inputs],
        "commands": [command],
        "backend_fingerprint": backend["fingerprint"],
        "dataset_fingerprint": dataset["fingerprint"],
        "device": config.runtime.device,
        "workers": config.runtime.workers,
        "platform": platform_info(),
        "output_dir": str(output),
    }
    atomic_json(output / "sample.json", evidence)
    evidence["artifact_manifest"] = manifest(output)
    return evidence
