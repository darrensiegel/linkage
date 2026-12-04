"""Offline test boundary: application tests cannot open network connections."""

import os
import socket

import pytest


@pytest.fixture(autouse=True)
def no_network(monkeypatch, request):
    if request.node.get_closest_marker("integration") is not None:
        if os.environ.get("FPLINK_RUN_INTEGRATION") != "1":
            pytest.skip(
                "Set FPLINK_RUN_INTEGRATION=1 to permit real resource/backend operations"
            )
        return

    def blocked(*args, **kwargs):
        raise AssertionError("Network access is forbidden in ordinary tests")

    monkeypatch.setattr(socket.socket, "connect", blocked)
    monkeypatch.setattr(socket, "create_connection", blocked)


@pytest.fixture
def captures(tmp_path):
    from PIL import Image

    root = tmp_path / "captures"
    root.mkdir()
    for finger in range(101, 111):
        for impression in range(1, 9):
            image = Image.new("L", (388, 374), 127)
            image.putpixel((0, 0), finger)
            image.putpixel((1, 0), impression)
            image.save(root / f"{finger}_{impression}.tif")
    return root


@pytest.fixture
def phase3_config(tmp_path, captures):
    from fplink.config import resolve_config

    return resolve_config(
        overrides={
            "dataset": {"root": captures},
            "runtime": {"work_dir": tmp_path / "work", "offline": True},
        }
    )


@pytest.fixture
def mock_backend(tmp_path, monkeypatch):
    from pathlib import Path

    from fplink.backends.nbis import NbisBackend

    backend = NbisBackend(tmp_path / "bins")
    monkeypatch.setattr(NbisBackend, "fingerprint", lambda self: {"identity": "a" * 64})

    def tool(command, **kwargs):
        assert kwargs["timeout"] == 120
        if command[0].endswith("mindtct"):
            Path(command[-1]).with_suffix(".xyt").write_text(
                "10 20 30 40\n50 60 70 80\n"
            )
        return ""

    monkeypatch.setattr("fplink.backends.nbis.run_checked", tool)
    return backend


@pytest.fixture
def prepared(phase3_config, mock_backend, monkeypatch):
    from pathlib import Path

    from fplink.protocol.enrollment import prepare_run

    monkeypatch.setattr(
        "fplink.protocol.enrollment.backend_for",
        lambda config: (mock_backend, {"paths": {"bin": str(mock_backend.bin_dir)}}),
    )
    return Path(prepare_run(phase3_config)["run_dir"])


@pytest.fixture
def ready(prepared, tmp_path):
    from fplink.config import CalibrationConfig
    from fplink.protocol.attack import finalize_attack
    from fplink.protocol.calibration import CalibrationInput, fit_threshold
    from fplink.protocol.enrollment import extract_run
    from fplink.protocol.search import OrderedScores

    extract_run(prepared)
    d = CalibrationInput(
        scores=OrderedScores(
            probe_ids=["b", "u"], gallery_ids=["a"], scores=[[10], [2]]
        ),
        mates={"b": "a", "u": None},
        intended_known=1,
        intended_unknown=1,
        backend_fingerprint="a" * 64,
    )
    decision = fit_threshold(d, CalibrationConfig())
    output = tmp_path / "ready"
    finalize_attack(prepared / "attack/nbis", decision, output)
    return output


@pytest.fixture
def phase4_analysis(prepared, mock_backend, monkeypatch):
    from pathlib import Path

    from fplink.protocol.calibration import calibrate_run
    from fplink.protocol.enrollment import extract_run

    extract_run(prepared)
    monkeypatch.setattr("fplink.backends.scoring.run_checked", lambda *a, **k: "42")
    result = calibrate_run(prepared)
    assert result["successful"]
    return Path(result["analysis_dir"])


@pytest.fixture
def phase4_linked(phase4_analysis, mock_backend, tmp_path):
    from fplink.protocol.linkage import LinkRuntime, link_package

    output = tmp_path / "phase4-link"
    assert link_package(
        phase4_analysis / "attack/nbis",
        output,
        LinkRuntime(nbis_bin_dir=mock_backend.bin_dir),
    )["successful"]
    return output


@pytest.fixture
def make_deepprint_analysis(prepared, phase3_config, monkeypatch):
    from pathlib import Path

    from test_deepprint_production import install_fake_worker

    from fplink.backends.deepprint_production import DeepPrintBackend
    from fplink.config import DeepPrintRecipe
    from fplink.protocol.calibration import CalibrationOptions, calibrate_run
    from fplink.protocol.enrollment import extract_run, prepare_run

    def make(alpha=None):
        run = prepared
        config = phase3_config
        if alpha is not None:
            config = config.model_copy(deep=True)
            config.deepprint = DeepPrintRecipe(
                preprocessing="grayscale", texture_weight=alpha
            )
            run = Path(prepare_run(config)["run_dir"])
        install_fake_worker(monkeypatch)
        monkeypatch.setattr(
            DeepPrintBackend, "fingerprint", lambda self: {"identity": "b" * 64}
        )
        provider = DeepPrintBackend(
            {
                "worker_python": "fake",
                "paths": {"source": "unused", "checkpoint": "unused"},
            },
            config.runtime,
        )
        monkeypatch.setattr(
            "fplink.protocol.enrollment.backend_for",
            lambda config: (provider, provider.record),
        )
        if alpha is not None:
            provider.record["enrollment_recipe"] = {"texture_weight": alpha}
        assert extract_run(run, backend="deepprint")["successful"]
        options = CalibrationOptions(method="fixed", fixed_threshold=0.5)
        analysis = Path(
            calibrate_run(run, options, backend="deepprint")["analysis_dir"]
        )
        return run, analysis

    return make
