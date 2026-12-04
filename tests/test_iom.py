"""Synthetic contracts for GRP-IoM on original DeepPrint embeddings."""

import numpy as np
import pytest
from typer.testing import CliRunner

from fplink.artifacts import read_json
from fplink.cli import app
from fplink.errors import ResourceError
from fplink.protocol.stages import exact_files


@pytest.mark.parametrize("alpha", [None, 0.3])
def test_iom_direct_end_to_end(make_deepprint_analysis, tmp_path, alpha):
    import shutil

    from fplink.backends.deepprint_scoring import validate_vector
    from fplink.backends.iom_scoring import validate_code
    from fplink.iom import encode, iom_experiment
    from fplink.protocol.attack import IoMAttackConfig, load_attack
    from fplink.protocol.export import load_export
    from fplink.protocol.linkage import link_package
    from fplink.protocol.stages import load_enrollment

    run, analysis = make_deepprint_analysis(alpha)
    before = exact_files(run)
    source, test_refs = load_attack(analysis / "attack/deepprint")
    _, _, _, _, private = load_enrollment(run, backend="deepprint")
    _, dev_refs = load_export(private / "calibration")
    output = tmp_path / "iom"
    args = [
        "iom-deepprint",
        "--run-dir",
        str(run),
        "--analysis-dir",
        str(analysis),
        "--output",
        str(output),
    ]
    invoked = CliRunner().invoke(app, args)
    assert invoked.exit_code == 0, invoked.output
    assert exact_files(run) == before
    report = read_json(output / "summary.json")
    assert report["status"] == "complete" and report["texture_weight"] == 0.5
    assert len(report["trials"]) == 3

    for name in ("same_key", "independent_keys"):
        directory = output / "draw-1" / name
        attack, codes = load_attack(directory / "attack")
        assert isinstance(attack, IoMAttackConfig)
        assert attack.schema_version == 8
        assert attack.iom.source_package_id == source.package_id
        development = read_json(directory / "development/input.json")
        assert set(development["scores"]["probe_ids"]).isdisjoint(
            ref.record_id for ref in codes["b"]
        )
        for side in ("a", "b"):
            key_side = "a" if name == "same_key" else side
            key = np.load(output / f"private/draw-1-{key_side}.npy", allow_pickle=False)
            for original, code in zip(test_refs[side], codes[side], strict=True):
                assert original.record_id == code.record_id
                assert np.array_equal(
                    encode(validate_vector(original.path), key),
                    validate_code(code.path),
                )
            for original in dev_refs[side]:
                code_path = directory / "development/templates" / original.path.name
                assert np.array_equal(
                    encode(validate_vector(original.path), key),
                    validate_code(code_path),
                )

    directory = output / "draw-1/independent_keys"
    isolated = tmp_path / "isolated-iom"
    shutil.copytree(directory / "attack", isolated)
    relink = tmp_path / "isolated-iom-link"
    assert link_package(isolated, relink)["successful"]
    for file in ("scores.csv", "predictions.csv"):
        assert (relink / file).read_bytes() == (directory / "link" / file).read_bytes()
    assert CliRunner().invoke(app, [*args, "--resume"]).exit_code == 0
    (output / "private/draw-1-a.npy").write_bytes(b"changed")
    with pytest.raises(ResourceError):
        iom_experiment(run, analysis, output, resume=True)


def test_iom_indices_and_agreement(tmp_path):
    from fplink.backends.iom_scoring import (
        DIRECTIONS,
        GROUPS,
        index_agreement,
        validate_code,
    )
    from fplink.iom import encode

    vector = np.zeros((2, 256), dtype=np.float32)
    vector[:, 0] = 1
    projections = np.zeros((2, GROUPS, DIRECTIONS, 256), dtype=np.float32)
    projections[0, :, 3, 0] = 2
    projections[1, :, 4, 0] = 1
    code = encode(vector.ravel(), projections)
    assert np.all(code[0] == 3) and np.all(code[1] == 4)
    other = code.copy()
    other[1, :] = 5
    assert index_agreement(code, other) == 0.5
    path = tmp_path / "code.npy"
    np.save(path, code, allow_pickle=False)
    assert np.array_equal(code, validate_code(path))
    code[0, 0] = DIRECTIONS
    np.save(path, code, allow_pickle=False)
    with pytest.raises(ResourceError, match="Invalid DeepPrint IoM template"):
        validate_code(path)


def test_iom_blocked_calibration_reports_ranking_without_acceptance(tmp_path):
    from types import SimpleNamespace

    from fplink.config import CalibrationConfig
    from fplink.iom import _calibrate

    intended = {"a": 0, "b": 0}
    decision, metrics = _calibrate(
        tmp_path / "development",
        SimpleNamespace(exported=intended, intended=intended),
        {"a": [], "b": []},
        [],
        {},
        "a" * 64,
        CalibrationConfig(),
    )
    assert decision.status == "blocked" and decision.policy is None
    assert set(metrics["original_cohort"]) == {"rank1"}
    assert "pairwise" not in metrics


def test_iom_rejects_templates_outside_sealed_enrollment(
    make_deepprint_analysis, tmp_path
):
    from fplink.backends.deepprint_scoring import validate_vector
    from fplink.iom import iom_experiment
    from fplink.protocol.attack import load_attack
    from fplink.resource_io import atomic_json, digest, fingerprint

    run, analysis = make_deepprint_analysis()
    source = analysis / "attack/deepprint"
    config, refs = load_attack(source)
    template = refs["a"][0].path
    vector = validate_vector(template).reshape(2, 256)
    np.save(template, np.roll(vector, 1, axis=1).ravel(), allow_pickle=False)
    content = config.model_dump(mode="json", exclude={"package_id"})
    content["template_hashes"][template.relative_to(source).as_posix()] = digest(
        template
    )
    atomic_json(
        source / "score_config.json", {**content, "package_id": fingerprint(content)}
    )
    load_attack(source)
    with pytest.raises(ResourceError, match="original DeepPrint embeddings"):
        iom_experiment(run, analysis, tmp_path / "iom")
