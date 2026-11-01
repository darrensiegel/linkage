"""Phase 4 AC-013..016, AC-018: private evaluation of frozen predictions."""

from __future__ import annotations

from pathlib import Path
from uuid import uuid4

from fplink.artifacts import bundle, checked_path, read_json, write_rows
from fplink.backends.registry import analysis_backend
from fplink.errors import ConfigError, ResourceError
from fplink.protocol.attack import load_attack
from fplink.protocol.calibration import load_decision
from fplink.protocol.linkage import load_link
from fplink.protocol.search import (
    DecisionPolicy,
    OrderedScores,
    Prediction,
    apply_policy,
    summarize_search,
)
from fplink.protocol.stages import (
    load_enrollment,
    load_stage,
    seal_stage,
    truth_projection,
)
from fplink.resource_io import atomic_json, digest, fingerprint


def rate(numerator: int, denominator: int) -> dict:
    return {
        "numerator": numerator,
        "denominator": denominator,
        "value": numerator / denominator if denominator else None,
        "undefined_reason": None if denominator else "no eligible observations",
    }


def evaluate_predictions(
    truth: list[dict],
    scores: OrderedScores,
    predictions: list[Prediction],
    policy: DecisionPolicy,
):
    a = {r["record_id"]: r["finger_id"] for r in truth if r["side"] == "a"}
    b = {r["record_id"]: r for r in truth if r["side"] == "b"}
    if len(a) != sum(r["side"] == "a" for r in truth) or len(b) != sum(
        r["side"] == "b" for r in truth
    ):
        raise ResourceError("Duplicate intended truth records")
    if set(scores.probe_ids) - set(b) or set(scores.gallery_ids) - set(a):
        raise ResourceError("Scores contain foreign cohort IDs")
    by_id = {p.b_record_id: p for p in predictions}
    if len(by_id) != len(predictions) or set(by_id) - set(b):
        raise ResourceError("Duplicate or foreign prediction IDs")
    expected = {
        p.b_record_id: p for p in apply_policy(summarize_search(scores), policy)
    }
    if any(
        identifier not in expected or pred != expected[identifier]
        for identifier, pred in by_id.items()
    ):
        raise ResourceError("Prediction disagrees with frozen scores/decision policy")
    counts = {
        f"{kind}_{outcome}": 0
        for kind in ("known", "unknown")
        for outcome in ("correct", "wrong", "rejected", "unscorable")
    }
    outcomes = []
    rank_eligible = rank_correct = mate_failures = 0
    score_rows = dict(zip(scores.probe_ids, scores.scores, strict=True))
    for identifier, row in b.items():
        known = row["membership"] == "overlap"
        kind = "known" if known else "unknown"
        mate = (
            next(
                (
                    identifier_a
                    for identifier_a, finger in a.items()
                    if finger == row["finger_id"]
                ),
                None,
            )
            if known
            else None
        )
        mate_failed = known and mate not in scores.gallery_ids
        mate_failures += mate_failed
        pred = by_id.get(identifier)
        rank = None
        reason = None
        if pred is None or pred.scoring_status != "success":
            outcome = "unscorable"
            reason = (
                "missing B enrollment"
                if identifier not in scores.probe_ids
                else "missing prediction"
                if pred is None
                else pred.scoring_status
            )
        else:
            if not pred.accepted:
                outcome = "rejected"
            elif known and pred.predicted_a_record_id == mate:
                outcome = "correct"
            else:
                outcome = "wrong"
            if known and not mate_failed:
                ranked = sorted(
                    (
                        (aid, value)
                        for aid, value in zip(
                            scores.gallery_ids, score_rows[identifier], strict=True
                        )
                        if value is not None
                    ),
                    key=lambda pair: (-pair[1], pair[0]),
                )
                rank = next(i + 1 for i, (aid, _) in enumerate(ranked) if aid == mate)
                rank_eligible += 1
                rank_correct += rank == 1
        counts[f"{kind}_{outcome}"] += 1
        outcomes.append(
            {
                "b_record_id": identifier,
                "known": known,
                "outcome": outcome,
                "unscorable_reason": reason,
                "mate_enrollment_failed": mate_failed,
                "true_rank": rank,
                "rank_unavailable_reason": None
                if rank is not None
                else "mate missing"
                if mate_failed
                else "unknown probe"
                if not known
                else "unscorable probe",
            }
        )
    nknown = sum(r["membership"] == "overlap" for r in b.values())
    nunknown = len(b) - nknown
    known_scorable = nknown - counts["known_unscorable"]
    unknown_scorable = nunknown - counts["unknown_unscorable"]
    accepted = counts["known_correct"] + counts["known_wrong"] + counts["unknown_wrong"]
    conditional = {
        "known_correct_acceptance": rate(counts["known_correct"], known_scorable),
        "known_wrong_acceptance": rate(counts["known_wrong"], known_scorable),
        "known_rejection": rate(counts["known_rejected"], known_scorable),
        "unknown_fpir": rate(counts["unknown_wrong"], unknown_scorable),
        "accepted_link_precision": rate(counts["known_correct"], accepted),
        "rank1": rate(rank_correct, rank_eligible),
    }
    original = {
        "known_correct_acceptance": rate(counts["known_correct"], nknown),
        "known_wrong_acceptance": rate(counts["known_wrong"], nknown),
        "known_rejection": rate(counts["known_rejected"], nknown),
        "known_unscorable": rate(counts["known_unscorable"], nknown),
        "unknown_fpir": rate(counts["unknown_wrong"], nunknown),
        "unknown_unscorable": rate(counts["unknown_unscorable"], nunknown),
        "rank1": rate(rank_correct, nknown),
    }
    genuine = impostor = rejected_genuine = accepted_impostor = failed_pairs = 0
    pair_scores = {"genuine": [], "impostor": []}
    for bid, values in zip(scores.probe_ids, scores.scores, strict=True):
        for aid, value in zip(scores.gallery_ids, values, strict=True):
            if value is None:
                failed_pairs += 1
                continue
            is_genuine = a[aid] == b[bid]["finger_id"]
            is_accepted = (
                policy.kind == "threshold"
                and policy.value is not None
                and value >= policy.value
            )
            pair_scores["genuine" if is_genuine else "impostor"].append(value)
            genuine += is_genuine
            impostor += not is_genuine
            rejected_genuine += is_genuine and not is_accepted
            accepted_impostor += not is_genuine and is_accepted
    metrics = {
        "schema_version": 1,
        "counts": {
            **counts,
            "intended_known": nknown,
            "intended_unknown": nunknown,
            "accepted": accepted,
            "mate_enrollment_failures": mate_failures,
            "rank_eligible": rank_eligible,
        },
        "coverage": {
            "intended_a": len(a),
            "enrolled_a": len(scores.gallery_ids),
            "intended_b": len(b),
            "enrolled_b": len(scores.probe_ids),
            "scorable_known": known_scorable,
            "scorable_unknown": unknown_scorable,
            "failed_comparisons": failed_pairs,
        },
        "conditional": conditional,
        "original_cohort": original,
        "pairwise": {
            "fmr": rate(accepted_impostor, impostor),
            "fnmr": rate(rejected_genuine, genuine),
            "label": "verification-pair diagnostics, not search FPIR",
        },
        "pair_scores": pair_scores,
    }
    return metrics, outcomes


def select_analysis(
    run: Path, analysis_dir: Path | None = None, package_id: str | None = None
) -> Path:
    if analysis_dir is not None:
        analysis = analysis_dir.absolute()
        try:
            relative = analysis.relative_to(run.absolute())
        except ValueError as exc:
            raise ResourceError("Analysis must belong to selected run") from exc
        checked_path(run.absolute(), str(relative))
        candidates = [analysis]
    else:
        candidates = sorted((run / "experiments").glob("*/*"))
    matches = []
    for candidate in candidates:
        if not (candidate / "calibration/manifest.json").is_file():
            continue
        if package_id is not None:
            config, _ = load_attack(candidate / f"attack/{analysis_backend(candidate)}")
            if config.package_id != package_id:
                continue
        matches.append(candidate)
    if len(matches) != 1:
        raise ConfigError(
            "Select exactly one compatible --analysis-dir; no latest-result guessing"
        )
    return matches[0]


def validate_analysis(run: Path, analysis: Path):
    backend = analysis_backend(analysis)
    prepared, protocol, enrolled, record, private = load_enrollment(
        run, backend=backend
    )
    request = read_json(analysis / "request.json")["scientific"]
    if request["run"] != prepared.model_dump() or request[
        "enrollment_sha256"
    ] != digest(run / f"enrollment.{analysis_backend(analysis)}.json"):
        raise ResourceError("Analysis is bound to different frozen enrollment")
    stage = load_stage(analysis / "calibration", "calibration")
    if stage.inputs != {"request_id": fingerprint(request)}:
        raise ResourceError("Calibration request identity mismatch")
    decision = load_decision(analysis / "calibration/decision.json")
    if (
        fingerprint(decision.model_dump(mode="json", exclude={"identity"}))
        != decision.identity
        or decision.backend_fingerprint != enrolled.backend_fingerprint
    ):
        raise ResourceError("Calibration decision identity mismatch")
    return prepared, protocol, enrolled, private, decision


def evaluate_run(
    run_dir: Path,
    predictions: Path,
    analysis_dir: Path | None = None,
    *,
    resume: bool = False,
) -> dict:
    run = run_dir.absolute()
    linked, summary, predicted, matrix = load_link(predictions)
    analysis = select_analysis(run, analysis_dir, summary.package_id)
    prepared, protocol, enrolled, private, decision = validate_analysis(run, analysis)
    config, refs = load_attack(analysis / f"attack/{analysis_backend(analysis)}")
    if getattr(config, "texture_weight", None) != read_json(analysis / "request.json")[
        "scientific"
    ].get("texture_weight"):
        raise ResourceError("Package/scientific scoring weight mismatch")
    if (
        config.package_id != summary.package_id
        or config.policy != summary.policy
        or config.decision_identity != decision.identity
        or decision.policy != summary.policy
        or enrolled.backend_fingerprint != summary.backend_fingerprint
    ):
        raise ResourceError("Prediction/package/policy/enrollment binding mismatch")
    if matrix.probe_ids != [r.record_id for r in refs["b"]] or matrix.gallery_ids != [
        r.record_id for r in refs["a"]
    ]:
        raise ResourceError("Prediction cohort/order does not match finalized package")
    inputs = {
        "recipe": "evaluation-v1",
        "run": fingerprint(prepared.model_dump()),
        "enrollment": digest(run / f"enrollment.{analysis_backend(analysis)}.json"),
        "package_id": config.package_id,
        "decision_id": decision.identity,
        "link_result": linked.identity,
    }
    if resume:
        matches = [
            p
            for p in (analysis / "evaluations").glob("*")
            if load_stage(p, "evaluation").inputs == inputs
        ]
        if len(matches) != 1:
            raise ConfigError(
                "Evaluation readback requires exactly one matching result"
            )
        metrics = read_json(matches[0] / "metrics.json")
        return {
            "evaluation_dir": str(matches[0]),
            "status": metrics["status"],
            "successful": metrics["status"] == "complete",
            "action": "reused",
        }
    truth = truth_projection(run, "test")
    metrics, outcomes = evaluate_predictions(truth, matrix, predicted, summary.policy)
    from fplink.research_diagnostics import fpir_uncertainty

    fpir = metrics["conditional"]["unknown_fpir"]
    metrics["uncertainty"] = {
        "unknown_fpir": fpir_uncertainty(fpir["numerator"], fpir["denominator"])
    }
    missing = (
        metrics["counts"]["known_unscorable"] + metrics["counts"]["unknown_unscorable"]
    )
    status = (
        "complete"
        if summary.status == "complete"
        and decision.status == "complete"
        and enrolled.status == "complete"
        and not missing
        else "incomplete"
    )
    from fplink.datasets.context import run_context

    context = run_context(run)
    metrics.update(
        {
            "status": status,
            "policy": summary.policy.model_dump(),
            "method": decision.method,
            "calibration_support": decision.support,
            "target_fpir": decision.target_fpir,
            "cohorts": protocol.counts,
            "protocol_seed": protocol.seed,
            "timings": {
                "attack": summary.timings,
                "enrollment": read_json(private / "timings.json"),
            },
            "backend_info": summary.backend_info,
            "inputs": inputs,
            "dataset_context": context,
            "limitations": [
                context["limitations"],
                "Zero empirical FPIR does not establish 1% population performance",
                "Pair scores sharing captures are dependent; no low-error accuracy claim",
            ],
        }
    )
    destination = analysis / "evaluations" / uuid4().hex
    with bundle(destination, run) as stage:
        atomic_json(stage / "metrics.json", metrics)
        write_rows(stage / "private_outcomes.jsonl", outcomes)
        # Descriptive sweep is evaluation only; it never calls the fitting service.
        candidates = [
            DecisionPolicy(kind="threshold", value=v)
            for v in sorted(
                {
                    p.best_score
                    for p in summarize_search(matrix)
                    if p.best_score is not None
                }
            )
        ] + [DecisionPolicy(kind="reject_all")]
        sweep = []
        for policy in candidates:
            diagnostic, _ = evaluate_predictions(
                truth, matrix, apply_policy(summarize_search(matrix), policy), policy
            )
            sweep.append(
                {
                    "label": "descriptive only, not threshold selection",
                    "policy": policy.model_dump(),
                    "known_correct": diagnostic["conditional"][
                        "known_correct_acceptance"
                    ]["value"],
                    "unknown_fpir": diagnostic["conditional"]["unknown_fpir"]["value"],
                }
            )
        atomic_json(
            stage / "descriptive_sweep.json",
            {
                "schema_version": 1,
                "label": "descriptive only, not threshold selection",
                "rows": sweep,
            },
        )
        seal_stage(stage, "evaluation", inputs)
    return {
        "evaluation_dir": str(destination),
        "status": status,
        "successful": status == "complete",
        "action": "evaluated",
    }
