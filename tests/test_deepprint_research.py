"""AC-003 AC-005 AC-007 AC-009: numeric study diagnostics and recipe compatibility."""

import numpy as np
import pytest

from fplink.errors import ResourceError
from fplink.research_diagnostics import diagnose_vectors, fpir_uncertainty


def test_branch_rank_margin_and_gallery_hubs():
    def v(t, m):
        out = np.zeros(512, dtype="<f4")
        out[t] = 1
        out[256 + m] = 1
        return out

    gallery = {"a": v(0, 0), "b": v(1, 1)}
    probes = {"p": v(0, 1), "u": v(1, 1)}
    result = diagnose_vectors(gallery, probes, {"p": "a", "u": None})
    assert result["texture"]["rank1"] == {"correct": 1, "known": 1}
    assert result["minutiae"]["rank1"] == {"correct": 0, "known": 1}
    assert result["texture"]["mate_margins"]["mean"] == 1
    assert result["minutiae"]["mate_margins"]["mean"] == -1
    assert result["minutiae"]["hub_max_fraction"] == 1
    assert result["equal"]["rank1"]["correct"] == 1  # stable opaque-ID tie
    assert result["equal"]["mate_margins"]["mean"] == 0


def test_uncertainty_reports_support_and_zero_upper_bound():
    value = fpir_uncertainty(0, 5)
    assert value["one_sided_exact_95_upper"] == pytest.approx(1 - 0.05**0.2)
    assert value["unknown_probes"] == 5
    assert fpir_uncertainty(0, 0)["wilson_95"] is None
    assert fpir_uncertainty(2, 37)["one_sided_exact_95_upper"] is None


def test_foreground_rule_is_image_only_and_clamped():
    from PIL import Image, ImageDraw

    from fplink.workers.deepprint_preprocessing import foreground_box

    im = Image.new("L", (200, 100), 255)
    ImageDraw.Draw(im).rectangle((60, 30, 139, 69), fill=0)
    assert foreground_box(im, None) == (0, 0, 200, 100)
    a = foreground_box(im, 0.1)
    b = foreground_box(im, 0.25)
    assert a[0] >= b[0] and a[2] <= b[2] and 0 <= b[0] < b[2] <= 200
    with pytest.raises(ValueError):
        foreground_box(Image.new("L", (20, 20), 255), 0.1)


def test_recipe_explicit_and_legacy_config_identity(phase3_config):
    from fplink.config import resolve_config
    from fplink.experiment import scientific_config

    assert "deepprint" not in scientific_config(phase3_config)
    c = resolve_config(
        overrides={
            "deepprint": {
                "preprocessing": "upstream-gabor",
                "ridge_width": 4,
                "texture_weight": 0.75,
            }
        }
    )
    assert c.deepprint is not None
    assert c.deepprint.texture_weight == 0.75
    assert scientific_config(c)["deepprint"]["ridge_width"] == 4


def test_extraction_identity_excludes_score_weight(phase3_config, monkeypatch):
    from fplink.backends.deepprint_production import DeepPrintBackend

    monkeypatch.setattr("fplink.backends.deepprint_production.check", lambda r: None)
    monkeypatch.setattr("fplink.backends.deepprint.validate_checkpoint", lambda p: None)
    monkeypatch.setattr(
        "fplink.backends.deepprint_research.check_environment", lambda r: None
    )
    r = {
        "paths": {"checkpoint": "unused"},
        "revision": "pin",
        "checkpoint_sha256": "a" * 64,
        "worker_lock_sha256": "b" * 64,
        "environment_inventory": "legacy",
        "research_environment": {"environment_inventory": "new"},
        "enrollment_recipe": {
            "preprocessing": "upstream-gabor",
            "ridge_width": 4,
            "foreground_margin": None,
            "texture_weight": 0.25,
        },
    }
    provider = DeepPrintBackend(r, phase3_config.runtime)
    before = provider.fingerprint()["identity"]
    r["enrollment_recipe"]["texture_weight"] = 0.75
    assert provider.fingerprint()["identity"] == before
    r["enrollment_recipe"]["ridge_width"] = 3
    assert provider.fingerprint()["identity"] != before


def test_weighted_package_runs_without_reextracting_on_weight_change(
    phase3_config, mock_backend, monkeypatch, tmp_path
):
    from pathlib import Path

    from test_deepprint_production import install_fake_worker

    from fplink.backends.deepprint_production import DeepPrintBackend
    from fplink.config import DeepPrintRecipe
    from fplink.protocol.attack import load_attack
    from fplink.protocol.calibration import CalibrationOptions, calibrate_run
    from fplink.protocol.enrollment import extract_run, prepare_run
    from fplink.protocol.linkage import LinkRuntime, link_package, load_link

    install_fake_worker(monkeypatch)
    monkeypatch.setattr(
        DeepPrintBackend, "fingerprint", lambda self: {"identity": "b" * 64}
    )
    config = phase3_config.model_copy(deep=True)
    config.deepprint = DeepPrintRecipe(preprocessing="grayscale", texture_weight=0.75)
    record = {
        "worker_python": "fake",
        "paths": {"source": "unused", "checkpoint": "unused"},
        "research_environment": {"worker_python": "fake"},
        "enrollment_recipe": config.deepprint.model_dump(),
    }
    provider = DeepPrintBackend(record, config.runtime)
    monkeypatch.setattr(
        "fplink.protocol.enrollment.backend_for", lambda c: (provider, record)
    )
    run = Path(prepare_run(config)["run_dir"])
    assert extract_run(run, backend="deepprint")["successful"]
    result = calibrate_run(
        run,
        CalibrationOptions(method="fixed", fixed_threshold=0.5),
        backend="deepprint",
    )
    package = Path(result["attack_dir"])
    metadata, _ = load_attack(package)
    assert metadata.schema_version == 4 and metadata.texture_weight == 0.75
    output = tmp_path / "weighted-link"
    assert link_package(package, output, LinkRuntime())["successful"]
    assert load_link(output)[3].scores == [[1.0] * 5 for _ in range(5)]


def test_odd_geometry_receives_only_white_parity_padding():
    from PIL import Image

    from fplink.workers.deepprint_preprocessing import preprocess

    seen = []

    class Helpers:
        @staticmethod
        def pad_and_resize_to_deepprint_input_size(array, fill):
            assert (array.shape[0] - array.shape[1]) % 2 == 0
            seen.append(array)
            return "tensor"

    tensor, details = preprocess(
        Image.new("L", (21, 20), 0), {"preprocessing": "grayscale"}, Helpers
    )
    assert tensor == "tensor" and details["parity_padding_right_bottom"] == [0, 1]
    assert np.all(seen[0][-1, :] == 255)


def test_finalization_rejects_threshold_from_another_weight(ready, tmp_path):
    # The finalizer must reject even when extraction identity agrees.
    import shutil

    from fplink.config import CalibrationConfig
    from fplink.protocol.attack import finalize_attack
    from fplink.protocol.calibration import (
        WeightedCalibrationInput,
        fit_threshold,
    )
    from fplink.protocol.search import OrderedScores

    original = tmp_path / "weighted-original"
    shutil.copytree(ready, original)
    # Use a minimal export stub to isolate the scoring-policy binding contract.
    from types import SimpleNamespace
    from unittest.mock import patch

    decision = fit_threshold(
        WeightedCalibrationInput(
            scores=OrderedScores(
                probe_ids=["p", "u"], gallery_ids=["a"], scores=[[0.9], [0.1]]
            ),
            mates={"p": "a", "u": None},
            intended_known=1,
            intended_unknown=1,
            backend_fingerprint="a" * 64,
            texture_weight=0.25,
        ),
        CalibrationConfig(),
    )
    with patch(
        "fplink.protocol.attack.load_export",
        return_value=(
            SimpleNamespace(texture_weight=0.75, compatibility_fingerprint="a" * 64),
            {},
        ),
    ):
        with pytest.raises(ResourceError, match="scoring weight mismatch"):
            finalize_attack(original, decision, tmp_path / "wrong-weight")


def test_study_calibrates_before_final_extraction_and_runs_once(
    phase3_config, monkeypatch, tmp_path
):
    from pathlib import Path

    from test_deepprint_production import install_fake_worker

    from fplink.artifacts import read_json
    from fplink.backends import deepprint_production
    from fplink.backends.deepprint_production import DeepPrintBackend
    from fplink.config import Counts, DeepPrintRecipe
    from fplink.protocol.enrollment import load_run, prepare_run
    from fplink.research_study import complete_study, precalibrate_study
    from fplink.resource_io import atomic_json, digest

    config = phase3_config.model_copy(deep=True)
    config.protocol.smoke_counts.test = Counts(overlap=2)
    config.deepprint = DeepPrintRecipe(preprocessing="grayscale", texture_weight=0.75)
    run = Path(prepare_run(config)["run_dir"])
    _, protocol = load_run(run)
    groups = {
        split: sorted(
            {s.capture.subject_group_id for s in protocol.slots if s.split == split}
        )
        for split in ["calibration", "test"]
    }
    declaration = tmp_path / "declaration.json"
    selection = tmp_path / "selection.json"
    atomic_json(
        declaration,
        {
            "development_people": [],
            "calibration_people": groups["calibration"],
            "final_people": groups["test"],
        },
    )
    atomic_json(
        selection,
        {
            "declaration_sha256": digest(declaration),
            "selected_recipe": config.deepprint.model_dump(mode="json"),
            "final_data_used": False,
        },
    )
    install_fake_worker(monkeypatch)
    original = deepprint_production.run_checked
    calls = []

    def tracked(command, **kwargs):
        calls.append({i["slot_id"] for i in read_json(Path(command[-1]))["inputs"]})
        return original(command, **kwargs)

    monkeypatch.setattr(deepprint_production, "run_checked", tracked)
    monkeypatch.setattr(
        DeepPrintBackend, "fingerprint", lambda self: {"identity": "b" * 64}
    )
    record = {
        "worker_python": "fake",
        "paths": {"source": "unused", "checkpoint": "unused"},
        "research_environment": {"worker_python": "fake"},
        "enrollment_recipe": config.deepprint.model_dump(),
    }
    provider = DeepPrintBackend(record, config.runtime)
    monkeypatch.setattr(
        "fplink.research_study.enrollment_backend", lambda n, c: (provider, record)
    )
    monkeypatch.setattr(
        "fplink.protocol.enrollment.backend_for", lambda c: (provider, record)
    )
    pre = tmp_path / "pre"
    assert precalibrate_study(run, declaration, selection, pre)["successful"]
    assert calls == [{s.record_id for s in protocol.slots if s.split == "calibration"}]
    assert not (run / "enrollment.deepprint.json").exists()
    result = complete_study(run, pre, tmp_path / "final")
    assert result["successful"] and result["decision_replayed_exactly"]
    assert calls[1] == {s.record_id for s in protocol.slots if s.split == "test"}
    with pytest.raises(FileExistsError):
        complete_study(run, pre, tmp_path / "second-final")

    second_run = Path(prepare_run(config)["run_dir"])
    with pytest.raises(ResourceError, match="final population has already been opened"):
        precalibrate_study(second_run, declaration, selection, tmp_path / "second-pre")


@pytest.mark.parametrize("dataset", ["fvc", "nist"])
def test_explicit_recipe_uses_same_workflow_for_both_inputs(
    dataset, phase3_config, mock_backend, monkeypatch, tmp_path
):
    from test_deepprint_production import install_fake_worker
    from test_main_selection import population
    from test_nist_manifest import config as nist_config

    from fplink.backends.deepprint_production import DeepPrintBackend
    from fplink.config import DeepPrintRecipe
    from fplink.experiment import run_experiment

    c = phase3_config.model_copy(deep=True)
    if dataset == "nist":
        root = tmp_path / "nist"
        population(root)
        c = nist_config(root, tmp_path, a_device="U", b_device="V")
    c.backends = ["deepprint"]
    c.deepprint = DeepPrintRecipe(
        preprocessing="upstream-gabor",
        ridge_width=4.0,
        foreground_margin=0.1,
        texture_weight=0.5,
    )
    install_fake_worker(monkeypatch)
    monkeypatch.setattr(
        DeepPrintBackend, "fingerprint", lambda self: {"identity": "b" * 64}
    )
    record = {
        "worker_python": "fake",
        "paths": {"source": "unused", "checkpoint": "unused"},
        "research_environment": {"worker_python": "fake"},
        "enrollment_recipe": c.deepprint.model_dump(),
    }
    provider = DeepPrintBackend(record, c.runtime)
    monkeypatch.setattr(
        "fplink.protocol.enrollment.backend_for", lambda c: (provider, record)
    )
    assert run_experiment(c)["successful"]


def test_study_rejects_membership_counts_different_from_declaration():
    from types import SimpleNamespace

    from fplink.research_study import check_population

    slots = [
        SimpleNamespace(split=s, capture=SimpleNamespace(subject_group_id=p))
        for s, p in [("calibration", "c"), ("test", "t")]
    ]
    protocol = SimpleNamespace(
        slots=slots, counts={"calibration": {"a": 1}, "test": {"a": 1}}
    )
    declaration = {
        "development_people": [],
        "calibration_people": ["c"],
        "final_people": ["t"],
        "counts": {"different": True},
    }
    with pytest.raises(ResourceError, match="membership counts"):
        check_population(
            protocol,
            declaration,
            {"recipe": "frozen"},
            {"selected_recipe": {"recipe": "frozen"}, "final_data_used": False},
        )
