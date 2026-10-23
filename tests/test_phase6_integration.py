"""AC-021: genuine opt-in dual-backend workflows; assets stay local.

AC-022 installed-wheel isolation/private evaluation is recorded in execution.md.
"""

import os
from pathlib import Path

import pytest

from fplink.artifacts import checked_path, read_json
from fplink.config import resolve_config
from fplink.experiment import RunOptions, run_experiment
from fplink.protocol.enrollment import load_run
from fplink.resource_io import atomic_json, digest

pytestmark = pytest.mark.integration


@pytest.mark.parametrize("dataset", ["fvc", "nist"])
def test_real_phase6(dataset):
    setting = f"FPLINK_PHASE6_{dataset.upper()}_CONFIG"
    if not os.environ.get(setting):
        pytest.skip(
            f"Supply {setting} with prepared local resources and metadata-declared cohort"
        )
    config = resolve_config(Path(os.environ[setting]))
    assert config.backends == ["nbis", "deepprint"]
    result = run_experiment(config)
    atomic_json(config.runtime.work_dir / "phase6-evidence.json", result)
    assert result["successful"], result
    run = Path(result["run_dir"])
    _, protocol = load_run(run)
    root = Path(read_json(run / "private/source.json")["root"])
    assert all(
        digest(checked_path(root, s.capture.relative_path)) == s.capture.source_sha256
        for s in protocol.slots
    )
    assert set(protocol.groups["calibration"]["overlap"]).isdisjoint(
        protocol.groups["test"]["overlap"]
    )
    compare = Path(result["comparison"]["comparison_dir"])
    metrics = read_json(compare / "metrics.json")
    assert metrics["support"]["probes"] > 0
    for name in ["nbis", "deepprint"]:
        enrollment = read_json(run / f"enrollment.{name}.json")
        assert all(
            v["failed"] == 0
            for split in enrollment["counts"].values()
            for v in split.values()
        )
        print(dataset, name, metrics["original"][name]["counts"], flush=True)
    config.runtime.resume = True
    assert run_experiment(config, RunOptions(run_dir=run))["action"] == "reused"
