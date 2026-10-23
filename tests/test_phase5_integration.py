"""AC-021, AC-026, AC-031: genuine local inputs, never ordinary test fixtures."""

import csv
import json
import os
from pathlib import Path
from uuid import uuid4

import pytest

from fplink.config import resolve_config, serialize_config
from fplink.datasets.adapters import prepare_dataset
from fplink.datasets.manifest import Capture
from fplink.datasets.preparation import inspect_dataset, resolve_inventory
from fplink.experiment import run_experiment
from fplink.protocol.enrollment import load_run
from fplink.protocol.partition import rng
from fplink.resource_io import atomic_json, digest

pytestmark = pytest.mark.integration


def test_real_phase5_nist():
    required = [
        "FPLINK_NIST_ROOT",
        "FPLINK_NIST_ERRATA",
        "FPLINK_NBIS_BIN_DIR",
        "FPLINK_NIST_WORK_DIR",
    ]
    if not all(os.environ.get(k) for k in required):
        pytest.skip(
            "Supply approved local NIST root/errata, NBIS bins, and a separate work directory"
        )
    work = Path(os.environ["FPLINK_NIST_WORK_DIR"])
    config = resolve_config(
        overrides={
            "dataset": {
                "name": "nist-sd302",
                "root": os.environ["FPLINK_NIST_ROOT"],
                "errata": os.environ["FPLINK_NIST_ERRATA"],
                "finger_position": "right_index",
                "capture_types": ["rolled"],
                "a_device": "U",
                "b_device": "V",
            },
            "resources": {"nbis_bin_dir": os.environ["FPLINK_NBIS_BIN_DIR"]},
            "runtime": {"work_dir": work, "offline": True, "device": "cpu"},
            "backends": ["nbis"],
        }
    )
    inspection = inspect_dataset(config)
    print(
        "Approved inventory:",
        {
            k: v
            for k, v in inspection.items()
            if k in {"captures", "people", "fingers", "rejected", "devices", "dpi"}
        },
        flush=True,
    )
    root, data, provenance = resolve_inventory(config)
    prepared = prepare_dataset(config, root, data)
    eligible = sorted(prepared.pairs)
    rng(733, "integration-cohort").shuffle(eligible)
    assert len(eligible) >= 40, (
        "Predeclared 40-person protocol blocked; do not choose people using scores"
    )
    selection_dir = work.parent / "phase5-inputs" / uuid4().hex
    selection_dir.mkdir(parents=True)
    selection = selection_dir / "selection.csv"
    with selection.open("w", newline="") as f:
        writer = csv.DictWriter(
            f, fieldnames=list(Capture.model_fields) + ["pair_id", "side"]
        )
        writer.writeheader()
        for person in eligible[:40]:
            pair = prepared.pairs[person]
            for side, r in [("a", pair.a), ("b", pair.b)]:
                row = r.model_dump()
                row["metadata_provenance"] = json.dumps(row["metadata_provenance"])
                writer.writerow({**row, "pair_id": person, "side": side})
    config.dataset.manifest = selection
    (selection_dir / "config.yaml").write_text(serialize_config(config))
    source_hashes = {
        r.relative_path: r.source_sha256
        for person in eligible[:40]
        for r in [prepared.pairs[person].a, prepared.pairs[person].b]
    }
    print(
        "Frozen integration input: 40 people, U/V, right index, rolled 500 DPI, seed 733",
        flush=True,
    )
    result = run_experiment(config)
    atomic_json(
        work / "phase5-evidence.json",
        {
            "workflow": result,
            "inspection": inspection,
            "full_source_snapshot": provenance["snapshot"],
            "config_path": str(selection_dir / "config.yaml"),
        },
    )
    assert result["successful"], result
    protocol = load_run(Path(result["run_dir"]))[1]
    assert len(protocol.slots) == 64 and protocol.counts["test"]["union"] == 28
    metrics = json.loads(
        (
            Path(result["stages"]["evaluation"]["evaluation_dir"]) / "metrics.json"
        ).read_text()
    )
    assert (
        metrics["counts"]["intended_known"] == 17
        and metrics["counts"]["intended_unknown"] == 5
    )
    assert all(digest(root / p) == sha for p, sha in source_hashes.items())
    assert (
        resolve_inventory(
            config.model_copy(
                update={"dataset": config.dataset.model_copy(update={"manifest": None})}
            )
        )[2]["snapshot"]
        == provenance["snapshot"]
    )
