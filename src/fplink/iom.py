"""Exploratory GRP-IoM on original DeepPrint embeddings."""

import secrets
import shutil
from pathlib import Path

import numpy as np

from fplink.artifacts import bundle, read_json
from fplink.backends.deepprint_scoring import validate_vector
from fplink.backends.iom_scoring import DIRECTIONS, GROUPS, METRIC, RECIPE, IoMScorer
from fplink.config import CalibrationConfig
from fplink.errors import ResourceError
from fplink.protocol.attack import attack_config, load_attack
from fplink.protocol.calibration import CalibrationInput, fit_threshold
from fplink.protocol.evaluation import evaluate_predictions, validate_analysis
from fplink.protocol.export import load_export
from fplink.protocol.linkage import link_package, load_link
from fplink.protocol.search import (
    DecisionPolicy,
    apply_policy,
    load_scores,
    summarize_search,
)
from fplink.protocol.stages import load_stage, seal_stage, truth_projection
from fplink.resource_io import atomic_json, digest, fingerprint

CONDITIONS = ("same_key", "independent_keys")
DRAWS = 3
SOURCE_EXPORT = "attack/deepprint/"


def new_projections():
    rng = np.random.default_rng(secrets.randbits(256))
    return rng.standard_normal((2, GROUPS, DIRECTIONS, 256), dtype=np.float32)


def encode(vector, projections):
    scores = projections @ vector.reshape(2, 1, 256, 1)
    return np.argmax(scores[..., 0], axis=-1).astype(np.uint8)


def _encode_records(refs, root, projections, identity):
    templates = root / "templates"
    templates.mkdir(parents=True)
    encoded = {"a": [], "b": []}
    for side in encoded:
        for ref in refs[side]:
            if digest(ref.path) != ref.sha256:
                raise ResourceError("IoM input template changed")
            vector = validate_vector(ref.path)
            path = templates / ref.path.name
            np.save(path, encode(vector, projections[side]), allow_pickle=False)
            encoded[side].append(
                ref.model_copy(
                    update={
                        "path": path,
                        "sha256": digest(path),
                        "compatibility_fingerprint": identity,
                    }
                )
            )
    return encoded


def _aggregate(truth, matrix, predictions, policy):
    metrics, _ = evaluate_predictions(truth, matrix, predictions, policy)
    metrics.pop("pair_scores")
    metrics["top_score_ties"] = sum(p.best_tie_count > 1 for p in predictions)
    return metrics


def _calibrate(root, config, refs, truth, projections, identity, settings):
    codes = _encode_records(refs, root, projections, identity)
    scores = root / "scores.csv"
    scored = IoMScorer(identity).score_matrix(codes["b"], codes["a"], scores)
    matrix = load_scores(scores, scored.model_dump())
    gallery_by_finger = {
        row["finger_id"]: row["record_id"] for row in truth if row["side"] == "a"
    }
    probes = {row["record_id"]: row for row in truth if row["side"] == "b"}
    data = CalibrationInput(
        scores=matrix,
        mates={
            probe: gallery_by_finger.get(probes[probe]["finger_id"])
            for probe in matrix.probe_ids
        },
        intended_known=sum(row["membership"] == "overlap" for row in probes.values()),
        intended_unknown=sum(row["membership"] == "b_only" for row in probes.values()),
        backend_fingerprint=identity,
        complete=config.exported == config.intended,
    )
    decision = fit_threshold(data, settings)
    atomic_json(root / "input.json", data.model_dump(mode="json"))
    atomic_json(root / "decision.json", decision.model_dump(mode="json"))
    # A blocked fit still yields a development ranking, with no test rule.
    policy = decision.policy or DecisionPolicy(kind="reject_all")
    predictions = apply_policy(summarize_search(matrix), policy)
    metrics = _aggregate(truth, matrix, predictions, policy)
    if decision.policy is None:
        metrics = {
            "conditional": {"rank1": metrics["conditional"]["rank1"]},
            "original_cohort": {"rank1": metrics["original_cohort"]["rank1"]},
            "coverage": metrics["coverage"],
            "top_score_ties": metrics["top_score_ties"],
        }
    return decision, metrics


def _test(root, source, config, refs, truth, projections, decision, condition):
    if decision.policy is None:
        return None
    package = root / "attack"
    codes = _encode_records(refs, package, projections, decision.backend_fingerprint)
    for name in config.record_hashes:
        shutil.copyfile(source / name, package / name)
    content = {
        **config.model_dump(mode="json", exclude={"package_id", "texture_weight"}),
        "schema_version": 8,
        "metric": METRIC,
        "coordinates": RECIPE,
        "origin": "search_calibrated",
        "compatibility_fingerprint": decision.backend_fingerprint,
        "policy": decision.policy.model_dump(mode="json"),
        "decision_identity": decision.identity,
        "coverage_complete": config.exported == config.intended
        and decision.status == "complete",
        "template_hashes": {
            ref.path.relative_to(package).as_posix(): ref.sha256
            for side in codes.values()
            for ref in side
        },
        "iom": {"condition": condition, "source_package_id": config.package_id},
    }
    attack = attack_config({**content, "package_id": fingerprint(content)})
    atomic_json(package / "score_config.json", attack.model_dump(mode="json"))
    linked = root / "link"
    link_package(package, linked)
    _, summary, predictions, matrix = load_link(linked)
    return {
        **_aggregate(truth, matrix, predictions, decision.policy),
        "status": summary.status,
    }


def _write_report(stage, data):
    lines = [
        "# GRP-IoM on original DeepPrint embeddings",
        "",
        f"Status **{data['status']}**. The development FPIR target was "
        f"**{data['target_fpir']:.1%}**.",
        "",
        "| Draw | Keys | Split | Rank-1 | Correct accepted | Wrong known accepted | Unknown accepted | Top-score ties | Policy |",
        "|---:|---|---|---:|---:|---:|---:|---:|---|",
    ]
    for trial in data["trials"]:
        for name, result in trial["conditions"].items():
            policy = result["policy"]
            rule = (
                "blocked"
                if policy is None
                else f"{policy['value']:.6g}"
                if policy["kind"] == "threshold"
                else "reject-all"
            )
            for split in ("development", "test"):
                metrics = result[split]
                if metrics is None:
                    continue
                rates = metrics["original_cohort"]
                values = [
                    "undefined"
                    if key not in rates or rates[key]["denominator"] == 0
                    else f"{rates[key]['numerator']}/{rates[key]['denominator']}"
                    for key in (
                        "rank1",
                        "known_correct_acceptance",
                        "known_wrong_acceptance",
                        "unknown_fpir",
                    )
                ]
                lines.append(
                    "| "
                    + " | ".join(
                        [
                            str(trial["draw"]),
                            name,
                            split,
                            *values,
                            str(metrics["top_score_ties"]),
                            rule,
                        ]
                    )
                    + " |"
                )
    lines.extend(["", *data["limitations"], ""])
    (stage / "report.md").write_text("\n".join(lines))


def iom_experiment(run_dir: Path, analysis_dir: Path, output: Path, *, resume=False):
    run, analysis, output = (
        path.absolute() for path in (run_dir, analysis_dir, output)
    )
    if not analysis.is_relative_to(run / "experiments/deepprint"):
        raise ResourceError("Select a DeepPrint analysis belonging to the run")
    if output.is_relative_to(run):
        raise ResourceError("Choose a separate IoM output outside the run")
    _, _, enrolled, private, baseline = validate_analysis(run, analysis)
    source = analysis / SOURCE_EXPORT
    original, test_refs = load_attack(source)
    enrolled_files = {
        name.removeprefix(SOURCE_EXPORT): sha
        for name, sha in enrolled.files.items()
        if name.startswith(SOURCE_EXPORT)
        and name != SOURCE_EXPORT + "score_config.json"
    }
    if (
        original.backend != "deepprint"
        or original.schema_version not in {3, 4}
        or original.decision_identity != baseline.identity
        or original.policy != baseline.policy
        or original.compatibility_fingerprint != enrolled.backend_fingerprint
        or {**original.record_hashes, **original.template_hashes} != enrolled_files
    ):
        raise ResourceError(
            "Select finalized original DeepPrint embeddings from this analysis"
        )
    inputs = {
        "recipe": RECIPE,
        "source_package": original.package_id,
        "enrollment": digest(run / "enrollment.deepprint.json"),
        "truth": digest(run / "private/truth.jsonl"),
        "target_fpir": baseline.target_fpir,
        "draws": DRAWS,
    }
    if resume:
        saved = load_stage(output, "iom")
        if saved.inputs != inputs:
            raise ResourceError("IoM readback inputs changed")
        status = read_json(output / "summary.json")["status"]
        return {
            "output_dir": str(output),
            "successful": status == "complete",
            "status": status,
            "action": "reused",
        }

    with bundle(output, Path(output.anchor)) as stage:
        stage.chmod(0o700)
        keys_dir = stage / "private"
        keys_dir.mkdir(mode=0o700)
        cal_config, cal_refs = load_export(private / "calibration")
        if (
            cal_config.backend != "deepprint"
            or cal_config.compatibility_fingerprint != enrolled.backend_fingerprint
        ):
            raise ResourceError(
                "Calibration export does not match DeepPrint enrollment"
            )
        cal_truth = truth_projection(run, "calibration")
        settings = CalibrationConfig(target_fpir=baseline.target_fpir)
        trials = []
        jobs = []
        for draw in range(1, DRAWS + 1):
            projections = {side: new_projections() for side in ("a", "b")}
            key_hashes = {}
            for side, key in projections.items():
                path = keys_dir / f"draw-{draw}-{side}.npy"
                np.save(path, key, allow_pickle=False)
                path.chmod(0o600)
                key_hashes[side] = digest(path)
            results = {}
            for name in CONDITIONS:
                b_app = "a" if name == "same_key" else "b"
                apps = {"a": "a", "b": b_app}
                identity = fingerprint(
                    {
                        "recipe": RECIPE,
                        "encoder": original.compatibility_fingerprint,
                        "keys": {side: key_hashes[app] for side, app in apps.items()},
                    }
                )
                root = stage / f"draw-{draw}" / name
                decision, metrics = _calibrate(
                    root / "development",
                    cal_config,
                    cal_refs,
                    cal_truth,
                    {side: projections[app] for side, app in apps.items()},
                    identity,
                    settings,
                )
                results[name] = {
                    "policy": decision.policy.model_dump() if decision.policy else None,
                    "calibration_status": decision.status,
                    "calibration_support": decision.support,
                    "development": metrics,
                }
                jobs.append((root, name, draw, decision, results[name]))
            trials.append({"draw": draw, "conditions": results})

        # Fit and save all rules before creating IoM codes for the test split.
        test_truth = truth_projection(run, "test")
        for root, name, draw, decision, result in jobs:
            key_a = np.load(keys_dir / f"draw-{draw}-a.npy", allow_pickle=False)
            key_b = (
                key_a
                if name == "same_key"
                else np.load(keys_dir / f"draw-{draw}-b.npy", allow_pickle=False)
            )
            result["test"] = _test(
                root,
                source,
                original,
                test_refs,
                test_truth,
                {"a": key_a, "b": key_b},
                decision,
                name,
            )
        status = (
            "complete"
            if all(
                result["test"] is not None and result["test"]["status"] == "complete"
                for *_, result in jobs
            )
            else "incomplete"
        )
        data = {
            "schema_version": 1,
            "status": status,
            "inputs": inputs,
            "target_fpir": settings.target_fpir,
            "groups_per_branch": GROUPS,
            "directions_per_group": DIRECTIONS,
            "texture_weight": 0.5,
            "trials": trials,
            "limitations": [
                "Both conditions hash the original DeepPrint embeddings directly. Same-key uses application A's projections on both sides. Independent keys use separate projections for A and B.",
                "Each rule is fitted on the frozen development split for its draw and condition. Split groups are people for SD302 and fingers for FVC, where person IDs are unavailable. Independent-key calibration measures how well direct index agreement can be thresholded when given labeled development data.",
                "Reject-all yields zero accepted links by definition. Use rank-1 and the same-key control to interpret the result.",
                "The three draws reuse the same previously evaluated captures. The comparison measures direct index agreement with private projection keys and does not test other linkage methods.",
            ],
        }
        atomic_json(stage / "summary.json", data)
        _write_report(stage, data)
        seal_stage(stage, "iom", inputs)
    return {
        "output_dir": str(output),
        "successful": status == "complete",
        "status": status,
        "action": "protected",
    }
