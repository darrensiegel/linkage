"""Synthetic numeric contracts, never empirical biometric accuracy evidence."""

from pathlib import Path

import numpy as np
import pytest
from typer.testing import CliRunner

from fplink.artifacts import read_json
from fplink.backends.deepprint_scoring import branch_score
from fplink.cli import app
from fplink.errors import ResourceError
from fplink.protection import new_key, protection_experiment, transform
from fplink.protocol.stages import exact_files


def test_orthogonal_branches_preserve_scores_and_exposure_recovers():
    rng = np.random.default_rng(12)
    vectors = rng.standard_normal((2, 2, 256))
    vectors /= np.linalg.norm(vectors, axis=2, keepdims=True)
    a, b = vectors.reshape(2, 512).astype("<f4")
    qa, qb = new_key(), new_key()
    for q in (qa, qb):
        assert np.allclose(q @ q.transpose(0, 2, 1), np.eye(256), atol=1e-12)
    for alpha in (None, 0, 0.3, 1):
        assert branch_score(transform(a, qa), transform(b, qa), alpha) == pytest.approx(
            branch_score(a, b, alpha), abs=3e-7
        )
        assert branch_score(
            transform(transform(a, qa), qa, inverse=True), b, alpha
        ) == pytest.approx(branch_score(a, b, alpha), abs=3e-7)
    assert np.max(np.abs(transform(a, qa) - transform(a, qb))) > 0.01
    assert np.allclose(transform(transform(a, qa), qa, inverse=True), a, atol=1e-7)
    with pytest.raises(ResourceError):
        transform(a, np.zeros((2, 10, 10)))


@pytest.mark.parametrize("alpha", [None, 0.3])
def test_protection_end_to_end(prepared, phase3_config, monkeypatch, tmp_path, alpha):
    from test_deepprint_production import install_fake_worker

    from fplink.backends.deepprint_production import DeepPrintBackend
    from fplink.config import DeepPrintRecipe
    from fplink.protocol.attack import load_attack
    from fplink.protocol.calibration import CalibrationOptions, calibrate_run
    from fplink.protocol.enrollment import extract_run, prepare_run
    from fplink.protocol.linkage import link_package, load_link

    if alpha is not None:
        phase3_config = phase3_config.model_copy(deep=True)
        phase3_config.deepprint = DeepPrintRecipe(
            preprocessing="grayscale", texture_weight=alpha
        )
        prepared = Path(prepare_run(phase3_config)["run_dir"])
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
    monkeypatch.setattr(
        "fplink.protocol.enrollment.backend_for",
        lambda config: (provider, provider.record),
    )
    if alpha is not None:
        provider.record["enrollment_recipe"] = {"texture_weight": alpha}
    assert extract_run(prepared, backend="deepprint")["successful"]
    options = CalibrationOptions(method="fixed", fixed_threshold=0.5)
    analysis = Path(
        calibrate_run(prepared, options, backend="deepprint")["analysis_dir"]
    )
    source = analysis / "attack/deepprint"
    baseline = analysis / "links/baseline"
    link_package(source, baseline)
    before = exact_files(analysis)
    output = tmp_path / "protected"
    result = CliRunner().invoke(
        app,
        [
            "protect-deepprint",
            "--run-dir",
            str(prepared),
            "--analysis-dir",
            str(analysis),
            "--baseline-link",
            str(baseline),
            "--output",
            str(output),
        ],
    )
    assert result.exit_code == 0, result.output
    assert exact_files(analysis) == before
    summary = read_json(output / "summary.json")
    assert summary["status"] == "complete"
    assert set(summary["conditions"]) == {
        "unprotected",
        "shared",
        "application_specific",
        "exposed",
        "legitimate_a",
        "legitimate_b",
    }
    original = load_link(baseline)[3]
    for condition in ("shared", "legitimate_a", "legitimate_b", "exposed"):
        matrix = load_link(output / condition / "link")[3]
        assert np.allclose(matrix.scores, original.scores, atol=4e-7)
    # Copied protected packages are standalone, containing no private keys/truth.
    import shutil

    isolated = tmp_path / "isolated"
    shutil.copytree(output / "application_specific/attack", isolated)
    cfg, _ = load_attack(isolated)
    assert cfg.schema_version == (5 if alpha is None else 6)
    assert not any("key" in name or "truth" in name for name in exact_files(isolated))
    link_package(isolated, tmp_path / "isolated-link")
    assert (
        protection_experiment(prepared, analysis, baseline, output, resume=True)[
            "action"
        ]
        == "reused"
    )
    with pytest.raises(ResourceError):
        protection_experiment(prepared, analysis, baseline, output)
    (output / "private/a_key.npy").write_bytes(b"changed")
    with pytest.raises(ResourceError):
        protection_experiment(prepared, analysis, baseline, output, resume=True)
