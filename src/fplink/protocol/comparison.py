"""Private, receipt-bound original and common-successful comparisons."""

from pathlib import Path

from fplink.artifacts import bundle, read_json, write_rows
from fplink.backends.registry import analysis_backend
from fplink.errors import ResourceError
from fplink.protocol.attack import load_attack
from fplink.protocol.evaluation import evaluate_predictions, validate_analysis
from fplink.protocol.linkage import load_link
from fplink.protocol.search import OrderedScores, apply_policy, summarize_search
from fplink.protocol.stages import load_stage, seal_stage, truth_projection
from fplink.resource_io import atomic_json, digest


def paired_support(truth, matrices):
    """Retain original membership; unavailable known mates never become unknown."""
    gallery = sorted(set.intersection(*(set(m.gallery_ids) for m in matrices)))
    candidates = set.intersection(*(set(m.probe_ids) for m in matrices))
    a_by_finger = {r["finger_id"]: r["record_id"] for r in truth if r["side"] == "a"}
    support = []
    kept = []
    for row in truth:
        if row["side"] != "b":
            continue
        rid = row["record_id"]
        mate = a_by_finger.get(row["finger_id"])
        reason = None
        if rid not in candidates:
            reason = "probe_unavailable"
        elif row["membership"] == "overlap" and mate not in gallery:
            reason = "mate_unavailable"
        elif not gallery:
            reason = "empty_common_gallery"
        else:
            for matrix in matrices:
                values = matrix.scores[matrix.probe_ids.index(rid)]
                if any(values[matrix.gallery_ids.index(g)] is None for g in gallery):
                    reason = "scoring_failed"
        support.append({"record_id": rid, "included": reason is None, "reason": reason})
        if reason is None:
            kept.append(rid)
    kept.sort()
    restricted = [
        OrderedScores(
            probe_ids=kept,
            gallery_ids=gallery,
            scores=[
                [
                    m.scores[m.probe_ids.index(p)][m.gallery_ids.index(g)]
                    for g in gallery
                ]
                for p in kept
            ],
        )
        for m in matrices
    ]
    # Include only known mates represented in the paired gallery. Unknown membership
    # remains from the original truth; no failure-dependent relabeling occurs.
    paired_truth = [
        r
        for r in truth
        if (r["side"] == "a" and r["record_id"] in gallery)
        or (r["side"] == "b" and r["record_id"] in kept)
    ]
    return support, restricted, paired_truth


def compare_analyses(
    run_dir, nbis_analysis, deepprint_analysis, output_dir, *, resume=False
):
    run = Path(run_dir).absolute()
    analyses = [Path(nbis_analysis).absolute(), Path(deepprint_analysis).absolute()]
    output = Path(output_dir).absolute()
    original = {}
    matrices = []
    policies = []
    bindings = {}
    for name, analysis in zip(["nbis", "deepprint"], analyses, strict=True):
        if (
            not analysis.is_relative_to(run / "experiments" / name)
            or analysis_backend(analysis) != name
        ):
            raise ResourceError("Comparison analysis/backend/run mismatch")
        _, _, enrolled, _, decision = validate_analysis(run, analysis)
        package, _ = load_attack(analysis / f"attack/{name}")
        if (
            decision.policy is None
            or package.decision_identity != decision.identity
            or package.policy != decision.policy
        ):
            raise ResourceError("Comparison package/decision mismatch")
        evaluations = list((analysis / "evaluations").glob("*"))
        if len(evaluations) != 1:
            raise ResourceError(
                "Comparison requires exactly one bound evaluation per analysis"
            )
        evaluated = load_stage(evaluations[0], "evaluation")
        if (
            evaluated.inputs.get("decision_id") != decision.identity
            or evaluated.inputs.get("package_id") != package.package_id
        ):
            raise ResourceError("Comparison evaluation binding mismatch")
        links = []
        for path in (analysis / "links").glob("*"):
            linked, summary, predictions, matrix = load_link(path)
            if (
                linked.identity == evaluated.inputs["link_result"]
                and summary.package_id == package.package_id
                and summary.policy == decision.policy
                and summary.backend_fingerprint == enrolled.backend_fingerprint
            ):
                links.append((linked, summary, matrix, path))
        if len(links) != 1:
            raise ResourceError("Comparison requires the evaluated sealed link")
        linked, summary, matrix, path = links[0]
        original[name] = read_json(evaluations[0] / "metrics.json")
        matrices.append(matrix)
        policies.append(decision.policy)
        bindings[name] = {
            "evaluation": evaluated.identity,
            "link": linked.identity,
            "decision": decision.identity,
            "scores": digest(path / "scores.csv"),
            "package": package.package_id,
            "enrollment": digest(run / f"enrollment.{name}.json"),
        }
    inputs = {
        "recipe": "common-gallery-fixed-policy-v1",
        "run": digest(run / "run.json"),
        "truth": digest(run / "private/truth.jsonl"),
        "analyses": bindings,
    }
    if resume:
        saved = load_stage(output, "comparison")
        if saved.inputs != inputs:
            raise ResourceError("Comparison readback inputs changed")
        metrics = read_json(output / "metrics.json")
        return {
            "comparison_dir": str(output),
            "status": metrics["status"],
            "successful": metrics["status"] == "complete",
            "action": "reused",
        }
    truth = truth_projection(run, "test")
    support, restricted, paired_truth = paired_support(truth, matrices)
    paired = {}
    outcomes = {}
    for name, matrix, policy in zip(
        ["nbis", "deepprint"], restricted, policies, strict=True
    ):
        paired[name], outcomes[name] = evaluate_predictions(
            paired_truth, matrix, apply_policy(summarize_search(matrix), policy), policy
        )
    has_support = bool(restricted[0].gallery_ids and restricted[0].probe_ids)
    complete = has_support and all(m["status"] == "complete" for m in original.values())
    metrics = {
        "schema_version": 1,
        "status": "complete"
        if complete
        else "incomplete"
        if has_support
        else "no_support",
        "interpretation": "Descriptive fixed-policy common-gallery comparison; gallery restriction changes search difficulty; no test recalibration.",
        "original": original,
        "paired": paired,
        "support": {
            "gallery": len(restricted[0].gallery_ids),
            "probes": len(restricted[0].probe_ids),
            "excluded": {
                reason: sum(r["reason"] == reason for r in support)
                for reason in [
                    "probe_unavailable",
                    "mate_unavailable",
                    "empty_common_gallery",
                    "scoring_failed",
                ]
            },
        },
    }
    with bundle(output, Path(output.anchor)) as stage:
        write_rows(stage / "private/support.jsonl", support)
        atomic_json(stage / "private/paired-outcomes.json", outcomes)
        atomic_json(stage / "metrics.json", metrics)
        lines = [
            "# Backend comparison",
            "",
            "Quality and coverage precede performance.",
            "",
            metrics["interpretation"],
            "",
            f"Paired support: {metrics['support']}",
            "",
        ]
        for name in ["nbis", "deepprint"]:
            lines.extend(
                [
                    f"## {name}",
                    "",
                    f"Original counts: {original[name]['counts']}",
                    f"Original conditional rates: {original[name]['conditional']}",
                    f"Original cohort rates: {original[name].get('original_cohort')}",
                    f"Original coverage: {original[name].get('coverage')}",
                    f"Dataset and selected capture context: {original[name].get('dataset_context')}",
                    f"Paired counts: {paired[name]['counts']}",
                    f"Paired conditional rates: {paired[name]['conditional']}",
                    f"Paired coverage: {paired[name].get('coverage')}",
                    f"Calibration support: {original[name].get('calibration_support')}",
                    f"Timings: {original[name].get('timings')}",
                    "",
                ]
            )
        lines.extend(
            [
                "Tiny FVC data and limited NIST unknown counts do not establish population FPIR guarantees.",
                "NIST data acknowledgment: Nail to Nail Fingerprint Capture Challenge.",
            ]
        )
        (stage / "report.md").write_text("\n".join(lines))
        seal_stage(stage, "comparison", inputs)
    return {
        "comparison_dir": str(output),
        "status": metrics["status"],
        "successful": complete,
        "action": "compared",
    }
