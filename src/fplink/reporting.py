"""Phase 4 AC-017..019: aggregate-only Markdown and headless plots."""

from __future__ import annotations

import json
import os
import tempfile
from importlib.metadata import version
from pathlib import Path
from uuid import uuid4

from fplink.artifacts import bundle, read_json
from fplink.errors import ConfigError, ResourceError
from fplink.protocol.evaluation import select_analysis, validate_analysis
from fplink.protocol.stages import load_stage, seal_stage
from fplink.resource_io import atomic_json


def display_rate(value: dict) -> str:
    if value["value"] is None:
        return f"undefined ({value['undefined_reason']}; {value['numerator']}/{value['denominator']})"
    return f"{value['numerator']}/{value['denominator']} = {value['value']:.4f}"


def render_report(stage: Path, data: dict, sweep: dict) -> None:
    # The renderer receives only aggregate data: no run/root/truth or opaque ID maps.
    lines = [
        "# Fingerprint Template Linkage — Research Report",
        "",
        "Fictional sensitive-service membership is a scenario label, not a claim about contributors.",
        "",
        "## Results and coverage",
        "",
        f"Status: **{data['status']}**. Method: `{data.get('method', 'blocked')}`.",
        "",
        f"Decision policy: `{json.dumps(data.get('policy'), sort_keys=True)}`.",
        "",
        "Known/unknown membership follows the original frozen cohort, including failed enrollments.",
    ]
    if "conditional" in data:
        lines += [
            "",
            "| Conditional metric | Count / denominator / rate |",
            "| --- | --- |",
        ]
        lines += [
            f"| {key} | {display_rate(value)} |"
            for key, value in data["conditional"].items()
        ]
        lines += [
            "",
            "## Original intended cohort",
            "",
            "| End-to-end metric | Count / denominator / rate |",
            "| --- | --- |",
        ]
        lines += [
            f"| {key} | {display_rate(value)} |"
            for key, value in data["original_cohort"].items()
        ]
        lines += [
            "",
            f"Coverage: `{json.dumps(data['coverage'], sort_keys=True)}`.",
            "",
            f"Outcome counts: `{json.dumps(data['counts'], sort_keys=True)}`.",
            "",
            f"Auxiliary pairwise FMR: {display_rate(data['pairwise']['fmr'])}; FNMR: {display_rate(data['pairwise']['fnmr'])}. These are verification-pair rates, not search FPIR.",
        ]
    lines += [
        "",
        "## Protocol, calibration, and limitations",
        "",
        f"Unknown FPIR uncertainty: `{json.dumps(data.get('uncertainty', {}), sort_keys=True)}`. Intervals require independent person-level probes; small samples do not establish a population 1% guarantee.",
        "",
        f"Frozen cohort counts/prevalence: `{json.dumps(data.get('cohorts', {}), sort_keys=True)}`.",
        "",
        f"Calibration support: `{json.dumps(data.get('calibration_support', {}), sort_keys=True)}`; target FPIR: `{data.get('target_fpir')}`.",
        "",
        str(
            data.get("dataset_context", {}).get(
                "limitations",
                "Legacy exploratory finger-level experiment; person identity unavailable. Zero observed errors cannot establish population FPIR guarantees.",
            )
        ),
        "",
        f"Dataset protocol context: `{json.dumps(data.get('dataset_context', {}), sort_keys=True)}`.",
        "",
        (
            f"Empirical unknown FPIR resolution is {100 * data['calibration_support']['unknown_resolution']:g} percentage points."
            if data.get("calibration_support", {}).get("unknown_resolution") is not None
            else "Empirical unknown FPIR resolution is unavailable."
        ),
        "",
        "The test threshold sweep is **descriptive only, not threshold selection**. It never changes the saved policy or primary predictions. Fixed-threshold runs are sensitivity analysis, not fitted FPIR compliance. Reject-all is a valid conservative policy; missing fitting support is a distinct blocked state.",
        "",
        "## Performance and runtime",
        "",
        f"Recorded timing/coverage evidence: `{json.dumps(data.get('timings', {}), sort_keys=True)}`.",
        "",
        "Matching execution-window wall time and summed matcher process durations are different; concurrent process durations overlap. Attack time includes loading/search/output. Bootstrap/download/build are excluded from those measurements. Cache reuse is identified separately from extraction; no benchmark or throughput target is implied.",
        "",
        "Templates remain biometric artifacts; absence of images does not make attack packages safe to publish.",
    ]
    if (data.get("policy") or {}).get("kind") == "reject_all":
        lines += [
            "",
            "Reject-all mechanically accepts no probes. Zero unknown acceptance under this policy does not establish a useful nontrivial operating point.",
        ]
    (stage / "report.md").write_text("\n".join(lines) + "\n")
    plots = stage / "plots"
    plots.mkdir()
    with tempfile.TemporaryDirectory(prefix=".mpl-", dir=stage) as cache:
        previous = os.environ.get("MPLCONFIGDIR")
        os.environ["MPLCONFIGDIR"] = cache
        try:
            import matplotlib

            matplotlib.use("Agg")
            from matplotlib import pyplot as plt

            fig, ax = plt.subplots()
            shown = False
            for label, values in data.get("pair_scores", {}).items():
                if values:
                    ax.hist(
                        values,
                        bins=min(12, max(2, len(set(values)))),
                        alpha=0.55,
                        label=label,
                    )
                    shown = True
            if shown:
                ax.legend()
            else:
                ax.text(
                    0.5,
                    0.5,
                    "No valid scored pairs",
                    ha="center",
                    transform=ax.transAxes,
                )
            ax.set(
                xlabel="BOZORTH3 similarity (higher is more similar)",
                ylabel="Scored pairs",
                title="Test pair scores — diagnostic only",
            )
            fig.tight_layout()
            fig.savefig(plots / "score_distributions.png")
            plt.close(fig)
            fig, ax = plt.subplots()
            rows = sweep.get("rows", [])
            finite = [row for row in rows if row["policy"]["kind"] == "threshold"]
            for key, label in [
                ("known_correct", "Known correct acceptance"),
                ("unknown_fpir", "Unknown search FPIR"),
            ]:
                points = [
                    (row["policy"]["value"], row[key])
                    for row in finite
                    if row.get(key) is not None
                ]
                if points:
                    ax.plot(
                        [p[0] for p in points],
                        [p[1] for p in points],
                        marker="o",
                        label=label,
                    )
            policy = data.get("policy") or {}
            if policy.get("kind") == "threshold":
                ax.axvline(
                    policy["value"],
                    linestyle="--",
                    color="black",
                    label="Frozen primary threshold",
                )
            if ax.lines:
                ax.legend()
            ax.text(
                0.02,
                0.02,
                f"Frozen policy: {policy.get('kind', 'blocked')}",
                transform=ax.transAxes,
            )
            ax.set(
                xlabel="Diagnostic threshold",
                ylabel="Conditional probe rate",
                ylim=(-0.05, 1.05),
                title="Descriptive only, not threshold selection",
            )
            fig.tight_layout()
            fig.savefig(plots / "threshold_tradeoff.png")
            plt.close(fig)
        finally:
            if previous is None:
                os.environ.pop("MPLCONFIGDIR", None)
            else:
                os.environ["MPLCONFIGDIR"] = previous


def report_run(
    run_dir: Path,
    analysis_dir: Path | None = None,
    *,
    evaluation_dir: Path | None = None,
    resume: bool = False,
) -> dict:
    run = run_dir.absolute()
    analysis = select_analysis(run, analysis_dir)
    _, protocol, enrolled, private, decision = validate_analysis(run, analysis)
    if evaluation_dir is not None:
        selected = evaluation_dir.absolute()
        if not selected.is_relative_to(analysis / "evaluations"):
            raise ResourceError("Evaluation does not belong to selected analysis")
        evaluations = [selected]
    else:
        evaluations = sorted((analysis / "evaluations").glob("*"))
    if len(evaluations) > 1:
        raise ConfigError("Select --evaluation-dir; multiple evaluations exist")
    if evaluations:
        evaluation = evaluations[0]
        saved = load_stage(evaluation, "evaluation")
        if saved.inputs.get("decision_id") != decision.identity:
            raise ResourceError("Report evaluation belongs to a different decision")
        metrics = read_json(evaluation / "metrics.json")
        sweep = read_json(evaluation / "descriptive_sweep.json")
        inputs = {
            "evaluation": saved.identity,
            "decision": decision.identity,
            "render_recipe": "basic-report-v2"
            if metrics.get("uncertainty")
            else "basic-report-v1",
            "matplotlib": version("matplotlib"),
        }
    else:
        if decision.status != "blocked":
            raise ResourceError("Evaluate actual predictions before reporting")
        metrics = {
            "status": "blocked",
            "policy": None,
            "method": decision.method,
            "calibration_support": decision.support,
            "target_fpir": decision.target_fpir,
            "cohorts": protocol.counts,
            "timings": {"enrollment": read_json(private / "timings.json")},
        }
        sweep = {"rows": []}
        inputs = {
            "decision": decision.identity,
            "render_recipe": "basic-report-v2"
            if metrics.get("uncertainty")
            else "basic-report-v1",
            "matplotlib": version("matplotlib"),
        }
    from fplink.datasets.context import run_context

    metrics.setdefault("dataset_context", run_context(run))
    if resume:
        matches = [
            p
            for p in (analysis / "reports").glob("*")
            if load_stage(p, "report").inputs == inputs
        ]
        if len(matches) != 1:
            raise ConfigError("Report readback requires exactly one matching result")
        return {
            "report_dir": str(matches[0]),
            "status": metrics["status"],
            "successful": metrics["status"] == "complete",
            "action": "reused",
        }
    destination = analysis / "reports" / uuid4().hex
    with bundle(destination, run) as stage:
        render_report(stage, metrics, sweep)
        atomic_json(stage / "metrics.json", metrics)
        atomic_json(
            stage / "rendering.json",
            {
                "schema_version": 1,
                "backend": "Agg",
                "matplotlib": version("matplotlib"),
            },
        )
        seal_stage(stage, "report", inputs)
    return {
        "report_dir": str(destination),
        "status": metrics["status"],
        "successful": metrics["status"] == "complete",
        "action": "reported",
    }
