"""Private, template-only exploratory branch diagnostics; no threshold fitting."""

from collections import Counter
from math import sqrt
from pathlib import Path
from statistics import NormalDist

import numpy as np

from fplink.artifacts import bundle
from fplink.backends.deepprint_scoring import branch_score, validate_vector
from fplink.errors import ResourceError
from fplink.protocol.attack import load_attack
from fplink.protocol.evaluation import validate_analysis
from fplink.protocol.stages import seal_stage, truth_projection
from fplink.resource_io import atomic_json, digest


def describe(values):
    if not values:
        return {"count": 0, "mean": None, "quantiles": None}
    return {
        "count": len(values),
        "mean": float(np.mean(values)),
        "quantiles": dict(
            zip(
                ["min", "p05", "median", "p95", "max"],
                np.quantile(values, [0, 0.05, 0.5, 0.95, 1]).tolist(),
                strict=True,
            )
        ),
    }


def diagnose_vectors(gallery, probes, mates):
    if set(probes) != set(mates) or not gallery:
        raise ResourceError("Diagnostics require gallery and matching private labels")
    results = {}
    for label, alpha in [
        ("texture", 1.0),
        ("minutiae", 0.0),
        ("equal", None),
        ("weight_0.25", 0.25),
        ("weight_0.5", 0.5),
        ("weight_0.75", 0.75),
    ]:
        genuine = []
        impostor = []
        margins = []
        rows = []
        hubs = Counter()
        correct = known = 0
        for pid, p in probes.items():
            scores = {gid: branch_score(p, g, alpha) for gid, g in gallery.items()}
            top = sorted(scores, key=lambda key: (-scores[key], key))[0]
            hubs[top] += 1
            mate = mates[pid]
            gap = None
            if mate in scores:
                known += 1
                correct += top == mate
                genuine.append(scores[mate])
                others = [v for gid, v in scores.items() if gid != mate]
                if others:
                    gap = scores[mate] - max(others)
                    # All selection margins share the weighted-average scale.
                    margins.append(gap / 2 if alpha is None else gap)
            impostor.extend(v for gid, v in scores.items() if gid != mate)
            rows.append(
                {
                    "probe": pid,
                    "top": top,
                    "mate": mate,
                    "mate_minus_best_impostor": gap,
                }
            )
        results[label] = {
            "texture_weight": alpha,
            "rank1": {"correct": correct, "known": known},
            "genuine": describe(genuine),
            "impostor": describe(impostor),
            "mate_margins": describe(margins),
            "hub_max_fraction": max(hubs.values(), default=0) / len(probes)
            if probes
            else None,
            "private_hub_counts": dict(hubs),
            "private_probe_outcomes": rows,
        }
    return results


def fpir_uncertainty(accepted, total):
    if not 0 <= accepted <= total:
        raise ResourceError("Invalid FPIR counts")
    interval = None
    upper = None
    if total:
        z = NormalDist().inv_cdf(0.975)
        p = accepted / total
        denom = 1 + z * z / total
        center = (p + z * z / (2 * total)) / denom
        half = z * sqrt(p * (1 - p) / total + z * z / (4 * total * total)) / denom
        interval = [max(0.0, center - half), min(1.0, center + half)]
        if accepted == 0:
            upper = 1 - 0.05 ** (1 / total)
    return {
        "unknown_accepted": accepted,
        "unknown_probes": total,
        "wilson_95": interval,
        "one_sided_exact_95_upper": upper,
        "assumption": "Independent person-level probes; repeated searches are not independent observations",
    }


def diagnose_branches(run_dir: Path, analysis_dir: Path, output: Path):
    run = run_dir.absolute()
    analysis = analysis_dir.absolute()
    if not analysis.is_relative_to(run / "experiments/deepprint"):
        raise ResourceError("Select a DeepPrint analysis belonging to the run")
    validate_analysis(run, analysis)
    package, refs = load_attack(analysis / "attack/deepprint")
    truth = truth_projection(run, "test")
    a = {r["finger_id"]: r["record_id"] for r in truth if r["side"] == "a"}
    by_b = {r["record_id"]: r for r in truth if r["side"] == "b"}
    gallery = {r.record_id: validate_vector(r.path) for r in refs["a"]}
    probes = {r.record_id: validate_vector(r.path) for r in refs["b"]}
    mates = {rid: a.get(by_b[rid]["finger_id"]) for rid in probes}
    data = diagnose_vectors(gallery, probes, mates)
    with bundle(output.absolute(), Path(output.absolute().anchor)) as stage:
        atomic_json(stage / "private/diagnostics.json", data)
        aggregates = {
            label: {k: v for k, v in values.items() if not k.startswith("private_")}
            for label, values in data.items()
        }
        atomic_json(stage / "summary.json", aggregates)
        seal_stage(
            stage,
            "branch-diagnostics",
            {
                "package": package.package_id,
                "truth": digest(run / "private/truth.jsonl"),
            },
        )
    return {"output_dir": str(output), "successful": True, "summary": aggregates}
