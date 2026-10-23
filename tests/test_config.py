"""AC-007 through AC-011, AC-013, AC-017: configuration boundaries."""

from pathlib import Path

import pytest
from hypothesis import given
from hypothesis import strategies as st

from fplink.config import merge, resolve_config, serialize_config
from fplink.errors import ConfigError


def config_file(tmp_path, text):
    path = tmp_path / "input.yaml"
    path.write_text(text)
    return path


def test_defaults(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    config = resolve_config()
    assert config.runtime.work_dir == tmp_path / "work"
    assert config.protocol.seed == 733
    assert config.protocol.mode == "smoke"
    assert config.backends == ["nbis"]
    assert config.runtime.device == "auto"
    assert list(tmp_path.iterdir()) == []


def test_precedence_and_false(tmp_path):
    path = config_file(
        tmp_path, "runtime: {workers: 2, offline: true}\nprotocol: {seed: 15}"
    )
    config = resolve_config(path, {"runtime": {"offline": False}})
    assert config.runtime.workers == 2
    assert config.runtime.offline is False
    assert config.protocol.seed == 15


@pytest.mark.parametrize(
    "text",
    [
        "[]",
        "runtime: {workers: 0}",
        "runtime: {workers: true}",
        "runtime: {offline: 'false'}",
        "runtime: {device: magic}",
        "backends: []",
        "backends: [nbis, nbis]",
        "extra: true",
        "runtime: {unknown: 1}",
        "protocol: {calibration_fraction: 1}",
        "calibration: {target_fpir: .nan}",
        "calibration: {method: fixed}",
        "protocol: {union_fractions: {overlap: 0.9}}",
        "protocol: {smoke_counts: {test: {overlap: 0}}}",
        "runtime: {workers: 1, workers: 2}",
        "!!python/object:os.system {}",
        "runtime: [",
        "{1: value}",
        "dataset: {name: nist-sd302}",
        "resources: {fvc_url: 'https://example.org/file?secret=value'}",
    ],
)
def test_invalid_configuration(tmp_path, text):
    with pytest.raises(ConfigError):
        resolve_config(config_file(tmp_path, text))
    assert not (tmp_path / "work").exists()


def test_yaml_error_does_not_echo_input(tmp_path):
    with pytest.raises(ConfigError) as error:
        resolve_config(config_file(tmp_path, "private-secret: ["))
    assert "private-secret" not in str(error.value)


def test_nist_override_after_merge(tmp_path):
    config = resolve_config(
        config_file(tmp_path, "dataset: {name: nist-sd302}"),
        {"dataset": {"root": tmp_path}},
    )
    assert config.protocol.mode == "main"
    assert config.dataset.root == tmp_path
    manifest = tmp_path / "manifest.csv"
    manifest.touch()
    assert resolve_config(
        overrides={"dataset": {"name": "nist-sd302", "manifest": manifest}}
    )


def test_input_path_type(tmp_path):
    with pytest.raises(ConfigError, match="existing file"):
        resolve_config(overrides={"resources": {"archive": tmp_path}})
    with pytest.raises(ConfigError, match="existing directory"):
        resolve_config(overrides={"dataset": {"root": tmp_path / "absent"}})


def test_examples():
    root = Path(__file__).resolve().parents[1]
    fvc = resolve_config(root / "configs/fvc-smoke.yaml")
    assert fvc.protocol.smoke_counts.calibration.model_dump() == {
        "overlap": 2,
        "a_only": 1,
        "b_only": 1,
    }
    assert fvc.protocol.smoke_counts.test.overlap == 4
    nist = resolve_config(root / "configs/nist-main.yaml", {"dataset": {"root": root}})
    assert nist.protocol.mode == "main"


def test_snapshot_round_trip_from_another_directory(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    config = resolve_config()
    path = config_file(tmp_path, serialize_config(config))
    elsewhere = tmp_path / "elsewhere"
    elsewhere.mkdir()
    monkeypatch.chdir(elsewhere)
    assert resolve_config(path) == config


@given(st.booleans(), st.integers(min_value=1, max_value=64))
def test_merge_preserves_explicit_values(offline, workers):
    result = merge(
        {"runtime": {"workers": 4, "offline": True}},
        {"runtime": {"offline": offline, "workers": workers}},
    )
    assert result["runtime"] == {"offline": offline, "workers": workers}


def test_workspace_root_symlink_rejected_before_resolution(tmp_path):
    target = tmp_path / "target"
    target.mkdir()
    alias = tmp_path / "alias"
    alias.symlink_to(target, target_is_directory=True)
    with pytest.raises(ConfigError, match="must not be a symlink"):
        resolve_config(overrides={"runtime": {"work_dir": alias}})
    assert list(target.iterdir()) == []
