"""Separate, hash-locked upstream-preprocessing environment; baseline stays intact."""

import shutil
from pathlib import Path

from fplink.backends.deepprint import CPU_INDEX, environment_inventory
from fplink.errors import ResourceError
from fplink.resource_io import digest, run_checked

WORKER = Path(__file__).resolve().parents[1] / "workers/deepprint_research_worker.py"
HELPER = WORKER.with_name("deepprint_preprocessing.py")
LOCK = WORKER.with_name("deepprint-research-requirements.txt")
KEY = "deepprint-research"


def check_environment(record):
    if record["lock_sha256"] != digest(LOCK) or digest(
        Path(record["paths"]["environment_lock"])
    ) != digest(LOCK):
        raise ResourceError(
            "Research worker lock changed; bootstrap the separate environment again"
        )
    if (
        environment_inventory(record["worker_python"])
        != record["environment_inventory"]
    ):
        raise ResourceError("Research environment changed; bootstrap again")


def prepare_environment(config, baseline, store):
    cached = store.cached(KEY)
    if cached and cached.get("lock_sha256") == digest(LOCK):
        check_environment(cached)
        return cached
    target = store.destination("environments", "deepprint-research")
    # Copy an already verified environment without modifying its packages or catalog.
    shutil.copytree(
        Path(baseline["worker_python"]).parent.parent, target, symlinks=True
    )
    python = target / "bin/python"
    args = [
        shutil.which("uv") or "uv",
        "pip",
        "sync",
        "--python",
        str(python),
        "--require-hashes",
        "--index-url",
        CPU_INDEX,
        "--extra-index-url",
        "https://pypi.org/simple",
        str(LOCK),
    ]
    if config.runtime.offline:
        args.append("--offline")
    run_checked(
        args, timeout=1800, log=store.operation_path / "research-environment.log"
    )
    copy = target / "requirements.research.lock.txt"
    shutil.copyfile(LOCK, copy)
    return store.save(
        KEY,
        {"environment_lock": copy},
        worker_python=str(python),
        environment_inventory=environment_inventory(str(python)),
        lock_sha256=digest(LOCK),
    )
