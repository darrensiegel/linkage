"""Phase 5 regression and Phase 6 AC-001 AC-002 AC-017 AC-018 AC-019
AC-020: same public workflow, differing configuration only.
"""

import json
from pathlib import Path

import pytest
from test_main_selection import population
from test_nist_manifest import config
from typer.testing import CliRunner

from fplink.cli import app
from fplink.config import serialize_config
from fplink.errors import ResourceError
from fplink.experiment import RunOptions, run_experiment
from fplink.protocol.enrollment import load_run


@pytest.fixture(params=["fvc", "nist"])
def dataset_config(request, phase3_config, tmp_path):
    if request.param == "fvc":
        return phase3_config
    root = tmp_path / "nist"
    population(root)
    return config(root, tmp_path, a_device="U", b_device="V")


def tools(mock_backend, monkeypatch):
    monkeypatch.setattr(
        "fplink.protocol.enrollment.backend_for",
        lambda c: (mock_backend, {"paths": {"bin": str(mock_backend.bin_dir)}}),
    )
    monkeypatch.setattr("fplink.backends.scoring.run_checked", lambda *a, **k: "42")


def test_same_complete_workflow(dataset_config, mock_backend, monkeypatch, tmp_path):
    tools(mock_backend, monkeypatch)
    result = run_experiment(dataset_config)
    assert result["successful"], result
    assert list(result["stages"]) == [
        "prepare",
        "enrollment",
        "calibration",
        "link",
        "evaluation",
        "report",
    ]
    run = Path(result["run_dir"])
    protocol = load_run(run)[1]
    report = Path(result["stages"]["report"]["report_dir"])
    text = (report / "report.md").read_text()
    assert str(dataset_config.dataset.root) not in text
    assert all(s.capture.subject_group_id not in text for s in protocol.slots)
    if protocol.schema_version == 2:
        assert "FVC" not in text and "person" in text
        assert len(protocol.slots) == 64
    resume = dataset_config.model_copy(deep=True)
    resume.runtime.resume = True
    assert run_experiment(resume, RunOptions(run_dir=run))["action"] == "reused"
    if protocol.schema_version == 2:
        (dataset_config.dataset.root / "extra.txt").write_text("changed snapshot")
        with pytest.raises(ResourceError, match="snapshot changed"):
            run_experiment(resume, RunOptions(run_dir=run))


def test_same_cli_argument_only(dataset_config, mock_backend, monkeypatch, tmp_path):
    tools(mock_backend, monkeypatch)
    path = tmp_path / "input.yaml"
    path.write_text(serialize_config(dataset_config))
    result = CliRunner().invoke(
        app, ["run", "--config", str(path), "--backend", "nbis"]
    )
    assert result.exit_code == 0, result.output
    assert json.loads(result.output)["successful"]


def test_private_evidence_and_selected_context(tmp_path):
    import csv

    from test_nist_manifest import write_manifest

    from fplink.artifacts import read_json
    from fplink.datasets.nist import inventory
    from fplink.datasets.preparation import inspect_dataset, verify_source_snapshot
    from fplink.protocol.enrollment import prepare_run
    from fplink.resource_io import digest

    root = tmp_path / "data"
    population(root)
    errata = tmp_path / "errata.txt"
    errata.write_text("synthetic errata evidence")
    data = inventory(root)
    selected = [r for r in data.records if r.finger_position == "right_index"]
    m = tmp_path / "selection.csv"
    write_manifest(m, selected)
    c = config(root, tmp_path, manifest=m, errata=errata, a_device="U", b_device="V")
    inspection = inspect_dataset(c)
    assert inspection["captures"] == 160
    assert inspection["dataset_context"]["manifest_selection"]["captures"] == 80
    assert inspection["dataset_context"]["inventory_scope"] == "root"
    run = Path(prepare_run(c)["run_dir"])
    context = read_json(run / "private/source.json")["dataset_context"]
    assert context["selected_summary"]["captures"] == 64
    assert context["selected_summary"]["people"] == 40
    assert context["selected_summary"]["dpi"] == {"500": 64}
    assert (
        run / "private/source-evidence/errata.txt"
    ).read_bytes() == errata.read_bytes()
    # A checksum-only change must invalidate the source snapshot even with valid images.
    parent = (root / selected[0].relative_path).parent
    table = parent.parent / "checksum_synthetic.csv"
    with table.open("w") as f:
        w = csv.writer(f)
        w.writerow(["sha256", "filename"])
        for p in sorted(parent.glob("*.png")):
            w.writerow([digest(p), p.name])
    c.dataset.inventory_scope = "manifest"
    run2 = Path(prepare_run(c)["run_dir"])
    table.write_text(table.read_text() + "\n")
    with pytest.raises(ResourceError, match="snapshot changed"):
        verify_source_snapshot(run2, c)


def test_changed_image_keeps_failed_mate_in_frozen_cohort(
    dataset_config, mock_backend, monkeypatch, tmp_path
):
    from fplink.protocol.calibration import calibrate_run
    from fplink.protocol.enrollment import extract_run, prepare_run
    from fplink.protocol.evaluation import evaluate_run
    from fplink.protocol.linkage import LinkRuntime, link_package

    tools(mock_backend, monkeypatch)
    run = Path(prepare_run(dataset_config)["run_dir"])
    before = load_run(run)[1]
    slot = next(
        s
        for s in before.slots
        if s.split == "test" and s.membership == "overlap" and s.side == "a"
    )
    (dataset_config.dataset.root / slot.capture.relative_path).write_bytes(
        b"changed after freeze"
    )
    enrollment = extract_run(run)
    assert enrollment["counts"]["test"]["a"]["failed"] == 1
    assert load_run(run)[1].model_dump() == before.model_dump()
    analysis = calibrate_run(run)
    assert analysis["attack_dir"] is not None
    output = tmp_path / "failed-mate-link"
    link_package(
        Path(analysis["attack_dir"]),
        output,
        LinkRuntime(nbis_bin_dir=mock_backend.bin_dir),
    )
    evaluation = evaluate_run(run, output, Path(analysis["analysis_dir"]))
    metrics = json.loads(
        (Path(evaluation["evaluation_dir"]) / "metrics.json").read_text()
    )
    assert metrics["counts"]["intended_known"] == before.counts["test"]["overlap"]
    assert metrics["counts"]["mate_enrollment_failures"] == 1
    assert metrics["counts"]["intended_unknown"] == before.counts["test"]["b_only"]


def test_both_backends_same_cli_contract(
    dataset_config, mock_backend, monkeypatch, tmp_path
):
    from test_deepprint_production import install_fake_worker

    from fplink.backends.deepprint_production import DeepPrintBackend

    install_fake_worker(monkeypatch)
    monkeypatch.setattr(
        DeepPrintBackend, "fingerprint", lambda self: {"identity": "b" * 64}
    )
    provider = DeepPrintBackend(
        {
            "worker_python": "fake",
            "paths": {"source": "unused", "checkpoint": "unused"},
        },
        dataset_config.runtime,
    )
    monkeypatch.setattr(
        "fplink.protocol.enrollment.backend_for",
        lambda c: (
            (provider, provider.record)
            if c.backends == ["deepprint"]
            else (mock_backend, {"paths": {"bin": str(mock_backend.bin_dir)}})
        ),
    )
    monkeypatch.setattr("fplink.backends.scoring.run_checked", lambda *a, **k: "42")
    c = dataset_config.model_copy(deep=True)
    c.backends = ["nbis", "deepprint"]
    path = tmp_path / "both.yaml"
    path.write_text(serialize_config(c))
    result = CliRunner().invoke(
        app,
        [
            "run",
            "--config",
            str(path),
            "--backend",
            "all",
            "--inference-batch-size",
            "3",
            "--score-block-size",
            "2",
        ],
    )
    assert result.exit_code == 0, result.output
    summary = json.loads(result.output)
    assert summary["successful"] and summary["comparison"]["successful"]
    c.runtime.resume = True
    assert (
        run_experiment(c, RunOptions(run_dir=Path(summary["run_dir"])))["action"]
        == "reused"
    )

    # A different internally valid calibration seal must not be accepted under
    # the earlier completed workflow receipt.
    from fplink.protocol.stages import load_stage, seal_stage

    analysis = Path(summary["backends"]["deepprint"]["calibration"]["analysis_dir"])
    old = load_stage(analysis / "calibration", "calibration")
    (analysis / "calibration" / "manifest.json").unlink()
    (analysis / "calibration" / "additional-evidence.txt").write_text(
        "changed valid seal"
    )
    seal_stage(analysis / "calibration", "calibration", old.inputs)
    with pytest.raises(ResourceError, match="calibration binding"):
        run_experiment(c, RunOptions(run_dir=Path(summary["run_dir"])))


def test_multi_resume_rejects_wrong_analysis(
    dataset_config, mock_backend, monkeypatch, tmp_path
):
    from test_deepprint_production import install_fake_worker

    from fplink.backends.deepprint_production import DeepPrintBackend
    from fplink.errors import ConfigError

    install_fake_worker(monkeypatch)
    monkeypatch.setattr(
        DeepPrintBackend, "fingerprint", lambda self: {"identity": "b" * 64}
    )
    provider = DeepPrintBackend(
        {
            "worker_python": "fake",
            "paths": {"source": "unused", "checkpoint": "unused"},
        },
        dataset_config.runtime,
    )
    monkeypatch.setattr(
        "fplink.protocol.enrollment.backend_for", lambda c: (provider, provider.record)
    )
    c = dataset_config.model_copy(deep=True)
    c.backends = ["deepprint"]
    result = run_experiment(c)
    assert result["successful"]
    c.runtime.resume = True
    with pytest.raises(ConfigError, match="analysis-dir"):
        run_experiment(
            c,
            RunOptions(
                run_dir=Path(result["run_dir"]), analysis_dir=tmp_path / "wrong"
            ),
        )
