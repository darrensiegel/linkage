"""Phase 6 numeric/worker/compatibility proof coverage (synthetic; no assets).

AC-003 AC-004 AC-005 AC-006 AC-007 AC-008 AC-009 AC-010 AC-011
AC-012 AC-013 AC-014 AC-015 AC-016 AC-017 AC-018 AC-019 AC-020
Integration evidence for encoder semantics and quality is separate.
"""

from pathlib import Path

import numpy as np
import pytest

from fplink.backends.base import TemplateRef
from fplink.backends.deepprint_scoring import DeepPrintScorer, validate_vector
from fplink.config import resolve_config
from fplink.errors import ConfigError, ResourceError
from fplink.protocol.enrollment import load_run, prepare_run
from fplink.protocol.search import (
    DecisionPolicy,
    OrderedScores,
    apply_policy,
    load_scores,
    summarize_search,
)
from fplink.resource_io import digest


def vector(root, name, a=1.0):
    v = np.zeros(512, dtype="<f4")
    v[0] = a
    v[256] = a
    path = root / (name + ".npy")
    np.save(path, v, allow_pickle=False)
    return path


def test_numeric_block_search_and_negative_scores(tmp_path):
    paths = [vector(tmp_path, "a"), vector(tmp_path, "b", -1)]
    refs = [
        TemplateRef(
            record_id=f"{i:032x}",
            path=p,
            sha256=digest(p),
            compatibility_fingerprint="a" * 64,
        )
        for i, p in enumerate(paths)
    ]
    results = []
    for size in [1, 2, 256]:
        output = tmp_path / f"{size}.csv"
        meta = DeepPrintScorer("a" * 64, size).score_matrix(refs, refs, output)
        scores = load_scores(output, meta.model_dump())
        assert scores.scores == [[2, -2], [-2, 2]]
        results.append(
            apply_policy(
                summarize_search(scores), DecisionPolicy(kind="threshold", value=1)
            )
        )
    assert results[0] == results[1] == results[2]
    assert all(p.accepted for p in results[0])


@pytest.mark.parametrize(
    "kind", ["zero", "nan", "shape", "dtype", "trailing", "object", "norm"]
)
def test_invalid_vector(tmp_path, kind):
    path = vector(tmp_path, "bad")
    v = np.load(path, allow_pickle=False)
    if kind == "zero":
        v[:] = 0
    if kind == "nan":
        v[4] = float("nan")
    if kind == "shape":
        v = v[:256]
    if kind == "dtype":
        v = v.astype("float64")
    if kind == "object":
        v = v.astype(object)
    if kind == "norm":
        v *= 0.5
    np.save(path, v)
    if kind == "trailing":
        with path.open("ab") as stream:
            stream.write(b"extra")
    with pytest.raises(ResourceError):
        validate_vector(path)


def test_float_policy_and_failed_pair(tmp_path):
    scores = OrderedScores(
        probe_ids=["p"], gallery_ids=["a", "b"], scores=[[-0.25, -0.25]]
    )
    result = apply_policy(
        summarize_search(scores), DecisionPolicy(kind="threshold", value=-0.25)
    )[0]
    assert result.best_tie_count == 2 and result.predicted_a_record_id == "a"
    with pytest.raises(ValueError):
        OrderedScores(probe_ids=["p"], gallery_ids=["a"], scores=[[float("inf")]])
    p = vector(tmp_path, "p")
    ref = TemplateRef(
        record_id="a" * 32, path=p, sha256="b" * 64, compatibility_fingerprint="a" * 64
    )
    meta = DeepPrintScorer("a" * 64).score_matrix([ref], [ref], tmp_path / "bad.csv")
    assert meta.failed_pairs == 1 and meta.status == "incomplete"


def test_prepare_both_backends_same_frozen_run(phase3_config):
    config = phase3_config.model_copy(update={"backends": ["nbis", "deepprint"]})
    run = Path(prepare_run(config)["run_dir"])
    before = (run / "protocol.json").read_bytes()
    _, protocol = load_run(run)
    assert len(protocol.slots) == 16
    assert (run / "protocol.json").read_bytes() == before


def test_runtime_controls(phase3_config):
    config = resolve_config(
        overrides={
            "runtime": {
                "inference_batch_size": 3,
                "score_block_size": 1,
                "worker_timeout_seconds": 50,
            }
        }
    )
    assert config.runtime.inference_batch_size == 3
    with pytest.raises(ConfigError):
        resolve_config(overrides={"runtime": {"inference_batch_size": 0}})


def install_fake_worker(monkeypatch):
    """Numeric contract fixture only; never empirical encoder evidence."""
    from fplink.artifacts import read_json
    from fplink.resource_io import atomic_json

    def worker(command, **kwargs):
        job_path = Path(command[-1])
        job = read_json(job_path)
        root = job_path.parent
        rows = []
        for item in job["inputs"]:
            path = vector(root, item["slot_id"])
            rows.append(
                {
                    "slot_id": item["slot_id"],
                    "status": "success",
                    "template": path.name,
                    "sha256": digest(path),
                }
            )
        atomic_json(
            root / "worker-result.json",
            {
                "schema_version": 2,
                "outcomes": rows,
                "timings": {"model_load_seconds": 0.0, "inference_seconds": 0.0},
            },
        )
        return ""

    monkeypatch.setattr("fplink.backends.deepprint_production.run_checked", worker)


def test_neural_worker_cache_and_source_change(prepared, phase3_config, monkeypatch):
    from fplink.artifacts import read_json
    from fplink.backends.deepprint_production import DeepPrintBackend
    from fplink.protocol.enrollment import ExtractionOverrides, extract_run
    from fplink.protocol.export import load_export

    install_fake_worker(monkeypatch)
    monkeypatch.setattr(
        DeepPrintBackend, "fingerprint", lambda self: {"identity": "b" * 64}
    )
    provider = DeepPrintBackend(
        {
            "worker_python": "fake",
            "paths": {"source": "unused", "checkpoint": "unused"},
        },
        phase3_config.runtime,
    )
    original = (prepared / "protocol.json").read_bytes()
    monkeypatch.setattr(
        "fplink.protocol.enrollment.backend_for",
        lambda config, provider=provider: (provider, provider.record),
    )
    result = extract_run(prepared, backend="deepprint")
    assert result["successful"]
    config, refs = load_export(prepared / "attack/deepprint")
    assert config.backend == "deepprint" and len(refs["a"]) == 5
    assert original == (prepared / "protocol.json").read_bytes()
    assert extract_run(prepared, ExtractionOverrides(resume=True), backend="deepprint")[
        "successful"
    ]
    # New run has identical scientific sources, new opaque IDs, and successful cache reuse.
    second = Path(prepare_run(phase3_config)["run_dir"])
    assert extract_run(second, backend="deepprint")["successful"]
    info = read_json(second / "enrollment.deepprint.json")
    private = second / info["backend_record"]
    timings = read_json(private.parent / "timings.json")
    assert timings["cache_hits"] == 16


def test_synthetic_two_backend_comparison(
    prepared, phase3_config, mock_backend, monkeypatch
):
    from fplink.backends.deepprint_production import DeepPrintBackend
    from fplink.protocol.calibration import CalibrationOptions, calibrate_run
    from fplink.protocol.comparison import compare_analyses
    from fplink.protocol.enrollment import extract_run
    from fplink.protocol.evaluation import evaluate_run
    from fplink.protocol.linkage import LinkRuntime, link_package

    install_fake_worker(monkeypatch)
    monkeypatch.setattr(
        DeepPrintBackend, "fingerprint", lambda self: {"identity": "b" * 64}
    )
    monkeypatch.setattr("fplink.backends.scoring.run_checked", lambda *a, **k: "42")
    assert extract_run(prepared)["successful"]
    analyses = {}
    for name in ["nbis", "deepprint"]:
        if name == "deepprint":
            provider = DeepPrintBackend(
                {
                    "worker_python": "fake",
                    "paths": {"source": "unused", "checkpoint": "unused"},
                },
                phase3_config.runtime,
            )
            monkeypatch.setattr(
                "fplink.protocol.enrollment.backend_for",
                lambda config, provider=provider: (provider, provider.record),
            )
            assert extract_run(prepared, backend=name)["successful"]
        analysis = calibrate_run(
            prepared,
            CalibrationOptions(method="fixed", fixed_threshold=0),
            backend=name,
        )
        assert analysis["successful"]
        path = Path(analysis["analysis_dir"])
        analyses[name] = path
        linked = link_package(
            Path(analysis["attack_dir"]),
            path / "links" / "one",
            LinkRuntime(nbis_bin_dir=mock_backend.bin_dir),
        )
        assert evaluate_run(prepared, Path(linked["output_dir"]), path)["successful"]
    compared = compare_analyses(
        prepared,
        analyses["nbis"],
        analyses["deepprint"],
        prepared / "comparisons" / "one",
    )
    assert compared["successful"]
    assert (
        compare_analyses(
            prepared,
            analyses["nbis"],
            analyses["deepprint"],
            prepared / "comparisons" / "one",
            resume=True,
        )["action"]
        == "reused"
    )


def test_paired_support_preserves_missing_mates():
    from fplink.protocol.comparison import paired_support

    truth = [
        {"record_id": "a1", "side": "a", "finger_id": "f1", "membership": "overlap"},
        {"record_id": "a2", "side": "a", "finger_id": "f2", "membership": "a_only"},
        {"record_id": "b1", "side": "b", "finger_id": "f1", "membership": "overlap"},
        {"record_id": "bu", "side": "b", "finger_id": "fu", "membership": "b_only"},
    ]
    m1 = OrderedScores(
        probe_ids=["b1", "bu"], gallery_ids=["a1", "a2"], scores=[[2, 1], [0, 0]]
    )
    m2 = OrderedScores(probe_ids=["b1", "bu"], gallery_ids=["a2"], scores=[[1], [0]])
    support, restricted, paired = paired_support(truth, [m1, m2])
    assert support[0]["reason"] == "mate_unavailable"
    assert all(m.probe_ids == ["bu"] and m.gallery_ids == ["a2"] for m in restricted)
    assert next(r for r in paired if r["record_id"] == "bu")["membership"] == "b_only"
    m2.scores[1][0] = None
    support, restricted, _ = paired_support(truth, [m1, m2])
    assert support[1]["reason"] == "scoring_failed" and not restricted[0].probe_ids


@pytest.mark.parametrize(
    "mode", ["crash", "reordered", "duplicate", "missing", "outside", "bad_hash"]
)
def test_worker_bad_results_keep_failed_slots(
    prepared, phase3_config, monkeypatch, mode
):
    from fplink.artifacts import read_json
    from fplink.backends.deepprint_production import DeepPrintBackend
    from fplink.protocol.enrollment import extract_run
    from fplink.resource_io import atomic_json

    install_fake_worker(monkeypatch)
    from fplink.backends import deepprint_production

    original = deepprint_production.run_checked

    def bad(command, **kwargs):
        if mode == "crash":
            raise ResourceError("worker timeout")
        original(command, **kwargs)
        p = Path(command[-1]).parent / "worker-result.json"
        v = read_json(p)
        if mode == "reordered":
            v["outcomes"].reverse()
        if mode == "duplicate":
            v["outcomes"][1] = v["outcomes"][0]
        if mode == "missing":
            v["outcomes"].pop()
        if mode == "outside":
            v["outcomes"][0]["template"] = "../outside.npy"
        if mode == "bad_hash":
            v["outcomes"][0]["sha256"] = "0" * 64
        atomic_json(p, v)

    monkeypatch.setattr(deepprint_production, "run_checked", bad)
    monkeypatch.setattr(
        DeepPrintBackend, "fingerprint", lambda self: {"identity": "b" * 64}
    )
    provider = DeepPrintBackend(
        {
            "worker_python": "fake",
            "paths": {"source": "unused", "checkpoint": "unused"},
        },
        phase3_config.runtime,
    )
    monkeypatch.setattr(
        "fplink.protocol.enrollment.backend_for", lambda c: (provider, provider.record)
    )
    result = extract_run(prepared, backend="deepprint")
    assert not result["successful"]
    assert (
        sum(v["failed"] for split in result["counts"].values() for v in split.values())
        == 16
    )


def test_small_file_huge_declared_shape_rejected_before_allocation(
    tmp_path, monkeypatch
):
    header = (
        b"{'descr': '<f4', 'fortran_order': False, 'shape': (1000000000000000000,), }\n"
    )
    path = tmp_path / "huge.npy"
    path.write_bytes(
        b"\x93NUMPY\x01\x00"
        + len(header).to_bytes(2, "little")
        + header
        + b"\x00" * 2048
    )

    def no_load(*args, **kwargs):
        raise AssertionError("Untrusted shape reached numpy loader")

    monkeypatch.setattr(np, "load", no_load)
    with pytest.raises(ResourceError):
        validate_vector(path)


def test_encoder_environment_recipe_invalidates_fingerprint(phase3_config, monkeypatch):
    from fplink.backends.deepprint_production import DeepPrintBackend

    monkeypatch.setattr("fplink.backends.deepprint_production.check", lambda r: None)
    monkeypatch.setattr("fplink.backends.deepprint.validate_checkpoint", lambda p: None)
    record = {
        "paths": {"checkpoint": "unused"},
        "revision": "pin",
        "checkpoint_sha256": "a" * 64,
        "worker_lock_sha256": "b" * 64,
        "environment_inventory": "first",
    }
    backend = DeepPrintBackend(record, phase3_config.runtime)
    before = backend.fingerprint()["identity"]
    record["environment_inventory"] = "second"
    assert backend.fingerprint()["identity"] != before
