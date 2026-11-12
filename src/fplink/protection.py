"""DeepPrint-only, post-baseline orthogonal protection experiment (section 3.9)."""

import secrets
import shutil
from pathlib import Path

import numpy as np

from fplink.artifacts import bundle, read_json
from fplink.backends.deepprint_scoring import validate_vector
from fplink.errors import ResourceError
from fplink.protocol.attack import attack_config, load_attack
from fplink.protocol.evaluation import evaluate_predictions, validate_analysis
from fplink.protocol.linkage import LinkRuntime, link_package, load_link
from fplink.protocol.stages import load_stage, seal_stage, truth_projection
from fplink.resource_io import atomic_json, digest, fingerprint

RECIPE = "deepprint-branch-orthogonal-v1"
CONDITIONS = ("unprotected", "shared", "application_specific", "exposed")


def new_key():
    """Independent branch matrices; private entropy is unrelated to protocol seeds."""
    rng = np.random.default_rng(secrets.randbits(256))
    matrices = []
    for _ in range(2):
        q, r = np.linalg.qr(rng.standard_normal((256, 256)))
        matrices.append(q * np.where(np.diag(r) < 0, -1.0, 1.0))
    return np.stack(matrices)


def transform(vector, key, *, inverse=False):
    if key.shape != (2, 256, 256) or not np.isfinite(key).all():
        raise ResourceError("Invalid protection key")
    return np.concatenate(
        [
            vector[i * 256 : (i + 1) * 256].astype(np.float64)
            @ (key[i].T if inverse else key[i])
            for i in range(2)
        ]
    ).astype("<f4")


def transform_package(
    source: Path, output: Path, keys, condition: str, *, inverse=False
):
    """Publish only opaque records, transformed templates and scoring config."""
    config, refs = load_attack(source)
    if config.backend != "deepprint":
        raise ResourceError("Protection accepts DeepPrint embeddings only")
    with bundle(output, Path(output.absolute().anchor)) as stage:
        (stage / "templates").mkdir()
        hashes = {}
        for side in ("a", "b"):
            shutil.copyfile(
                source / f"{side}_records.jsonl", stage / f"{side}_records.jsonl"
            )
            for ref in refs[side]:
                relative = ref.path.relative_to(source)
                destination = stage / relative
                np.save(
                    destination,
                    transform(validate_vector(ref.path), keys[side], inverse=inverse),
                    allow_pickle=False,
                )
                validate_vector(destination)
                hashes[relative.as_posix()] = digest(destination)
        content = config.model_dump(mode="json", exclude={"package_id"})
        origin = getattr(config, "protection", None)
        content.update(
            {
                "schema_version": 6
                if getattr(config, "texture_weight", None) is not None
                else 5,
                "template_hashes": hashes,
                "record_hashes": {n: digest(stage / n) for n in config.record_hashes},
                "protection": {
                    "recipe": RECIPE,
                    "condition": condition,
                    "source_package_id": origin.source_package_id
                    if origin
                    else config.package_id,
                },
            }
        )
        protected = attack_config({**content, "package_id": fingerprint(content)})
        atomic_json(stage / "score_config.json", protected.model_dump(mode="json"))
        load_attack(stage)


def _metrics(package, linked, truth):
    config, refs = load_attack(package)
    _, summary, predictions, matrix = load_link(linked)
    if summary.package_id != config.package_id or summary.policy != config.policy:
        raise ResourceError("Protection link/package binding mismatch")
    if matrix.probe_ids != [r.record_id for r in refs["b"]] or matrix.gallery_ids != [
        r.record_id for r in refs["a"]
    ]:
        raise ResourceError("Protection cohort mismatch")
    metrics, _ = evaluate_predictions(truth, matrix, predictions, config.policy)
    metrics.pop("pair_scores")  # aggregate reports contain no per-template scores
    metrics["status"] = summary.status
    return metrics


def protection_experiment(
    run_dir: Path,
    analysis_dir: Path,
    baseline_link: Path,
    output: Path,
    *,
    resume=False,
):
    run, analysis, output = (p.absolute() for p in (run_dir, analysis_dir, output))
    if not analysis.is_relative_to(run / "experiments/deepprint"):
        raise ResourceError(
            "Select an unprotected DeepPrint analysis belonging to the run"
        )
    _, _, enrolled, _, decision = validate_analysis(run, analysis)
    source = analysis / "attack/deepprint"
    config, _ = load_attack(source)
    if config.backend != "deepprint" or getattr(config, "protection", None) is not None:
        raise ResourceError("Select original unprotected DeepPrint templates")
    if (
        config.decision_identity != decision.identity
        or config.policy != decision.policy
        or config.compatibility_fingerprint != enrolled.backend_fingerprint
        or getattr(config, "texture_weight", None)
        != read_json(analysis / "request.json")["scientific"].get("texture_weight")
    ):
        raise ResourceError("Protection calibration/enrollment binding mismatch")
    baseline, summary, _, _ = load_link(baseline_link)
    if summary.package_id != config.package_id:
        raise ResourceError("Baseline must use the selected unprotected package")
    inputs = {
        "recipe": RECIPE,
        "source_package": config.package_id,
        "baseline_link": baseline.identity,
        "truth": digest(run / "private/truth.jsonl"),
        "decision": decision.identity,
    }
    if resume:
        saved = load_stage(output, "protection")
        if saved.inputs != inputs:
            raise ResourceError("Protection readback inputs changed")
        result = read_json(output / "summary.json")
        return {
            "output_dir": str(output),
            "successful": result["status"] == "complete",
            "action": "reused",
        }
    truth = truth_projection(run, "test")
    with bundle(output, Path(output.anchor)) as stage:
        # The complete experiment is private; copy only individual attack directories
        # for standalone linkage. Never copy this parent or private key directories.
        stage.chmod(0o700)
        private = stage / "private"
        private.mkdir(mode=0o700)
        qa, qb = new_key(), new_key()
        for name, key in (("a", qa), ("b", qb)):
            path = private / f"{name}_key.npy"
            np.save(path, key, allow_pickle=False)
            path.chmod(0o600)
        results = {"unprotected": _metrics(source, baseline_link, truth)}
        for condition, keys in (
            ("shared", {"a": qa, "b": qa}),
            ("application_specific", {"a": qa, "b": qb}),
            ("legitimate_a", {"a": qa, "b": qa}),
            ("legitimate_b", {"a": qb, "b": qb}),
        ):
            package = stage / condition / "attack"
            transform_package(source, package, keys, condition)
            linked = stage / condition / "link"
            link_package(package, linked, LinkRuntime())
            results[condition] = _metrics(package, linked, truth)
        # Expose the actual keys and undo the application-specific protection.
        exposed = stage / "exposed/attacker_keys"
        exposed.mkdir(parents=True, mode=0o700)
        for name in ("a", "b"):
            shutil.copyfile(private / f"{name}_key.npy", exposed / f"{name}_key.npy")
        recovered = stage / "exposed/attack"
        transform_package(
            stage / "application_specific/attack",
            recovered,
            {
                side: np.load(exposed / f"{side}_key.npy", allow_pickle=False)
                for side in ("a", "b")
            },
            "exposed",
            inverse=True,
        )
        link_package(recovered, stage / "exposed/link", LinkRuntime())
        results["exposed"] = _metrics(recovered, stage / "exposed/link", truth)
        status = (
            "complete"
            if all(r["status"] == "complete" for r in results.values())
            and decision.status == "complete"
            and enrolled.status == "complete"
            else "incomplete"
        )
        data = {
            "schema_version": 1,
            "status": status,
            "inputs": inputs,
            "policy": config.policy.model_dump(),
            "conditions": results,
            "legitimate_matching_scope": "Same retained A/B captures scored in a common application coordinate system; includes genuine and impostor verification pairs. No additional captures or test-set threshold fitting.",
            "limitations": [
                "Demonstration only; orthogonal transforms preserve within-application geometry and are invertible when keys are exposed.",
                "No resistance claim against alignment, known-pair or learned attacks; keys are stored locally, not in a production secret manager.",
                "The unchanged unprotected calibration policy measures a direct attacker; protected-space adaptive calibration is not evaluated.",
                "Float32 rounding can affect ties and decisions at a threshold.",
                "Reject-all supplies no nontrivial legitimate acceptance evidence; zero FPIR then follows mechanically from the policy.",
            ],
        }
        atomic_json(stage / "summary.json", data)
        lines = [
            "# DeepPrint linkage protection (3.9)",
            "",
            f"Status: {status}",
            "",
            "NBIS minutiae and original DeepPrint artifacts remain in their original analyses. This is a separate third result set.",
            "",
            "Frozen policy: `" + str(data["policy"]) + "`",
            "",
            "| Condition | Rank-1 | Known correct acceptance | Unknown FPIR | Pair FMR | Pair FNMR |",
            "|---|---:|---:|---:|---:|---:|",
        ]

        def show(rate):
            return (
                "undefined"
                if rate["value"] is None
                else f"{rate['value']:.6g} ({rate['numerator']}/{rate['denominator']})"
            )

        for name in (*CONDITIONS, "legitimate_a", "legitimate_b"):
            r = results[name]
            lines.append(
                "| "
                + name
                + " | "
                + " | ".join(
                    show(v)
                    for v in (
                        r["conditional"]["rank1"],
                        r["conditional"]["known_correct_acceptance"],
                        r["conditional"]["unknown_fpir"],
                        r["pairwise"]["fmr"],
                        r["pairwise"]["fnmr"],
                    )
                )
                + " |"
            )
        lines.extend(
            [
                "",
                data["legitimate_matching_scope"],
                "",
                *data["limitations"],
                "",
                "Private experiment: biometric templates and secret keys are retained here. Copy only individual attack packages for isolated linkage. Exposed/attack contains attacker-recovered templates; exposed/attacker_keys contains the compromised matrices.",
            ]
        )
        (stage / "report.md").write_text("\n".join(lines) + "\n")
        seal_stage(stage, "protection", inputs)
    return {
        "output_dir": str(output),
        "successful": status == "complete",
        "status": status,
        "action": "protected",
    }
