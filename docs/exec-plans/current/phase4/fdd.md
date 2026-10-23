# Phase 4 — First Complete Linkage Experiment - Functional Design Document

## 1. Executive Summary

Complete the NBIS/FVC pipeline with calibration-only threshold fitting, separately finalized template-only packages, independent linkage, failure-aware evaluation, and basic reports. Reuse Phase 3 enrollment/scoring; preserve its immutable artifacts and uncalibrated export loader.

Publish each new analysis under a fresh versioned directory. Use small Python services, typed JSON/CSV, and Matplotlib; no workflow engine, new matcher, or database is needed. Standalone link receives a finalized package and compatible NBIS runtime, never a run directory or private truth.

## 2. Requirements & Assumptions

[PRD](prd.md) and [requirements](requirements.yml) define scope: NBIS CPU and FVC smoke only. Default calibration has 2 known/1 unknown probes; test has 4 known/1 unknown. These are intended counts, not guarantees of enrollment/scoring success. Public selection seeds remain separate from private record randomness.

Search calibration maximizes correct known-probe acceptance subject to empirical unknown-probe FPIR ≤ configured target, default 0.01. It requires usable known/unknown calibration support; fixed thresholds are explicit sensitivity settings. No pairwise-FMR substitution, test tuning, one-to-one assignment, margins, or accuracy target.

Recorded failures may allow useful conditional results, but never full scientific success. Comprehensive interrupted-stage recovery, NIST, neural production integration, and Colab remain later work.

## 3. Repository Context Summary

| Existing boundary | Integration decision |
| --- | --- |
| `config.py`: search/fixed calibration settings and runtime controls | Reuse models; add optional stage overrides without mutating frozen config |
| `protocol/enrollment.py`: prepared/enrolled manifests, private calibration, strict extract resume | Add read-only validated enrollment loading; do not invoke extraction resume from post-enrollment stages because it checks raw inputs |
| `protocol/export.py`: schema-1 uncalibrated `ScoreConfig` and `load_export` | Preserve their contracts; add a separate schema-2 finalized-package loader/builder |
| `NbisBackend.score_matrix`: ordered genuine scores, explicit failure/empty states | Reuse; add backward-compatible timing metadata needed to distinguish matching from loading/search |
| `artifacts.py`: contained references, guard/bundle publication, hash readback | Reuse; add exact stage-file inventories without hidden-file exclusions |
| `cli.py`: run/calibrate/link/evaluate/report placeholders | Replace with presentation adapters; preserve existing Phase 1–3 commands |

No calibration, linkage decision, metric, or plotting implementation currently exists. Current enrollment manifests hash `attack/nbis`; editing that package would invalidate enrollment integrity.

## 4. Proposed Design

### 4.1 Component Roles & Interactions

- `protocol/search.py`: pure ordered-gallery summaries, stable rank ties, decision-policy application; shared by fitting and linkage.
- `protocol/calibration.py`: restricted calibration inputs, candidate evaluation, decision receipts, and run-side calibration orchestration.
- `protocol/attack.py`: build/load schema-2 packages, exact allowlist validation, and public package identity. Reuse Phase 3 record models and copied-template rules.
- `protocol/linkage.py`: template-only runtime resolution, scoring, predictions, and result publication; no enrollment/truth/run-loader imports.
- `protocol/evaluation.py`: private joins, provenance validation, ranks, counts/denominators, and descriptive sweeps.
- `reporting.py`: aggregate Markdown and headless plots from validated evaluation/calibration outputs.
- `experiment.py`: direct stage sequencing, status accumulation, analysis selection/readback, and final summary. No generic dependency scheduler.
- `artifacts.py` and `cli.py`: typed artifact loading/publication and CLI adaptation respectively.

### 4.2 State & Data Flow

1. `run` resolves existing config/overrides, rejects unsupported production settings, acquires/imports FVC, prepares frozen cohorts, and enrolls NBIS through existing services.
2. Load immutable enrollment state. Project **calibration-only** records, truth, and coverage into `CalibrationInput`; score calibration templates with their compatible backend.
3. Fit and seal a `DecisionPolicy`/calibration receipt. Only after that publication may finalization read the test export and copy it into a new ready package.
4. Link that package through the standalone service. It produces predictions and ordered scores without truth or source access.
5. Evaluate using private intended test truth, published enrollment, the exact finalized package, and the actual link result. Generate aggregate report/plots last.
6. Record `complete|incomplete|blocked` and stage paths in a final workflow result. Keep valid independent diagnostics on failure; never silently replace a failed stage with a different method/backend.

### 4.3 Lifecycle & Ownership

An analysis is `created → calibration published → attack published → link result published → evaluation published → report published`. Each published stage is immutable and independently sealed. A blocked calibration publishes diagnostics without a usable policy/package; diagnostics can still be reported.

Preparation/enrollment remain owned by Phase 3. Calibration owns private fitting evidence; the finalized package contains only public test records/templates and decision compatibility metadata. Link owns predictions/scores; evaluation alone reads test truth. Reports consume aggregate evaluation projections, never arbitrary run-private dictionaries.

### 4.4 Alternatives Considered

- Editing schema-1 exports is simpler superficially but invalidates completed enrollment and widens an established strict loader; use a separate schema-2 bundle instead.
- Pairwise threshold fitting cannot enforce the search FPIR rule; share gallery-max decisions between calibration and linkage.
- An infinite numeric threshold complicates JSON and validation; represent reject-all as a tagged policy.
- Automatic latest-result selection or in-place overwrite risks using stale thresholds/predictions; use explicit analysis/result IDs and reject ambiguity.
- A workflow framework and extra metric libraries add no value for tiny FVC matrices; use direct calls and transparent integer counts.

## 5. Interfaces

New application APIs, independent of Typer:

```python
fit_threshold(data: CalibrationInput, settings: CalibrationConfig) -> CalibrationDecision
summarize_search(scores: OrderedScores) -> list[ProbeSummary]
apply_policy(probes: list[ProbeSummary], policy: DecisionPolicy) -> list[Prediction]

calibrate_run(run_dir: Path, options: CalibrationOptions) -> CalibrationResult
finalize_attack(enrollment_export: Path, decision: DecisionReceipt, output: Path) -> AttackPackage
link_package(attack_dir: Path, output: Path, runtime: LinkRuntime) -> LinkResult
evaluate_run(run_dir: Path, predictions: Path, analysis_dir: Path | None = None) -> EvaluationResult
report_run(run_dir: Path, analysis_dir: Path | None = None) -> ReportResult
run_experiment(config: AppConfig, options: RunOptions) -> ExperimentResult
```

`CalibrationInput` contains only calibration opaque A/B IDs/template refs, calibration truth projection, intended/usable counts, and calibration-specific fingerprints. It has no test records/scores/truth or unrestricted run accessor. The wrapper may verify run-wide hash integrity before projection; fitting identity and policy depend only on the restricted projection. Changing test data may invalidate a run's integrity, but cannot change an otherwise identical fit.

`LinkRuntime` supplies optional `nbis_bin_dir`, workers, and offline setting. Resolve explicit `--nbis-bin-dir` first, otherwise all three required tools from one PATH-visible directory; reject mixed/incompatible installations. No catalog/workspace lookup, downloads, environment installation, or private absolute tool paths embedded in packages. Run-side calibration may use the hashed private backend record; standalone link cannot.

CLI retains required names/options and adds only selectors/controls:

```bash
fplink run --dataset fvc2002-db1-b --backend nbis --work-dir ./work
fplink calibrate --run-dir RUN --backend nbis [--method search_fpir|fixed] [--target-fpir FLOAT] [--fixed-threshold FLOAT]
fplink link --attack-dir READY_PACKAGE --output RESULT_DIR [--nbis-bin-dir BIN] [--workers N] [--offline]
fplink evaluate --run-dir RUN --predictions RESULT_DIR_OR_CSV [--analysis-dir ANALYSIS]
fplink report --run-dir RUN [--analysis-dir ANALYSIS]
```

Run/calibrate reuse optional offline/workers/device and explicit-false precedence. Calibrate returns both `analysis_dir` and finalized `attack_dir`; it seals calibration before reading test templates. A CSV prediction argument requires its sibling result manifest/scores; an unbound bare CSV is rejected. Evaluate/report select a unique compatible analysis/result or require explicit selection, never choose the newest silently. Multiple evaluation results require `--evaluation-dir` for report.

Existing-run overrides are saved in the analysis request, not frozen `config.resolved.yaml`. Optional `--config` on calibrate projects only calibration/runtime values; changed dataset/protocol/enrollment settings are rejected. CLI controls override that projection, then frozen settings. Fixed mode requires an explicit finite threshold and never follows automatically from blocked search fitting.

Add `--run-dir` for `run --resume` and `--analysis-dir` for stage readback. Resume without its required selector is a configuration error. Only matching published outputs are reopened; no repair/retry of interrupted work. Exit 0 means complete validated work, including a valid reject-all outcome; 1 means blocked/incomplete/operational failure; 2 means invalid/unsupported arguments/configuration. `allow_partial` never hides failed-record scientific coverage.

## 6. Data Model & Storage

### Calibration and decision rules

All new models forbid extra fields, version schemas explicitly, and serialize strict JSON without NaN/infinity. Validate matrix shape, ordered IDs, one result per required pair, finite nonnegative integer NBIS scores, and compatibility before search summaries.

`ProbeSummary`: opaque B ID, best candidate/score, runner-up score, best-score tie count, and scoring status. For a complete nonempty row, sort by `(-score, opaque_a_id)`; runner-up is the second candidate even when tied. Empty gallery has unavailable status/null scores; an incomplete row cannot produce an accepted decision from its partial maximum.

`DecisionPolicy` is one of:

```json
{"kind":"threshold","value":42.0}
{"kind":"reject_all","value":null}
```

Threshold application is `best_score >= value`; reject-all rejects every **scorable** probe. Neither policy turns an unavailable row into a valid rejection. Fixed finite negative thresholds are permitted as explicit sensitivity settings, consistent with existing config; observed NBIS scores remain nonnegative.

For search fitting, consider every distinct complete calibration gallery maximum as a threshold, plus reject-all. These candidates span all possible acceptance sets, including accepting every scorable row. Maximize correct known acceptances under `unknown_accepted / usable_unknown <= target_fpir`. Resolve equal objectives by fewer unknown acceptances, then the most conservative policy (higher threshold; reject-all most conservative). Compare counts against the saved target without rounding displayed rates for eligibility.

Known/unknown labels derive from **intended calibration membership**, never presence of a surviving mate. Fitting support requires a nonempty usable gallery, at least one usable known probe with its mate enrolled, and at least one usable original-unknown probe. Recorded enrollment failures may reduce usable support with explicit coverage/incomplete status; they are never relabeled. Corruption or incomplete score rows among the published calibration templates blocks fitting rather than silently dropping comparisons. Insufficient support yields `blocked`, not reject-all or a guessed fixed threshold.

`CalibrationDecision`: method, status, policy if supported, backend/score recipe, target, intended/usable counts, candidate objectives, achieved count/rate, unknown resolution `1/n`, excluded/failed counts, calibration-input fingerprint, and decision identity. Fixed mode records sensitivity origin and actual diagnostic support if available, with no claim of learned FPIR compliance. A supported policy with recorded failures can remain useful, but its enclosing analysis/run is incomplete.

### Versioned artifacts

```text
RUN/                                      # existing Phase 3 artifacts unchanged
  experiments/nbis/<analysis-id>/
    request.json                          # effective settings, frozen input identities
    calibration/
      decision.json, input.json, scores.csv, scores.csv.json, manifest.json
    attack/nbis/
      a_records.jsonl, b_records.jsonl, score_config.json, templates/<opaque>.xyt
    evaluations/<evaluation-id>/
      metrics.json, private_outcomes.jsonl, descriptive_sweep.csv, manifest.json
    reports/<report-id>/
      report.md, plots/score_distributions.png, plots/threshold_tradeoff.png, manifest.json
    workflow.json                         # terminal orchestrator result when applicable
RESULT_DIR/                               # standalone link output; may live outside RUN
  predictions.csv, scores.csv, scores.csv.json, failures.jsonl, result.json
```

Each directory is a separate staged publication; later stages never add files to an earlier stage's sealed file inventory. Calibration input/scores and per-probe evaluation outcomes remain private local analysis data. Report files are aggregate projections. `workflow.json` points to exact immutable stage/result identities, not inferred latest paths; external result paths remain private metadata.

Schema-2 `score_config.json` contains backend compatibility fingerprint/metric/direction/default-coordinate recipe, tagged decision policy, `search_calibrated|fixed` origin, opaque decision identity, test intended/exported counts/completeness, hashes of the two record files and every template, and `package_id`. Compute package identity from canonical config content excluding `package_id` itself. No private calibration records, source hashes, seeds, protocol IDs, run paths, or binary installation paths enter it. New `load_attack` accepts only schema 2; existing `load_export` continues accepting only schema 1. Unknown schemas fail explicitly.

Record/template files retain Phase 3 allowlists and private-randomized IDs/order. Recopy files independently; reject traversal, links/hardlinks, special files, extras, and hidden sidecars. Package hashes establish identity/integrity, not publisher authenticity or safety to publish biometric artifacts.

`Prediction` fields: `b_record_id`, nullable `predicted_a_record_id`, nullable best/runner-up scores, `threshold` (finite value or null for reject-all), `accepted`, `scoring_status`, and best-tie count. The result manifest carries the full policy, package/record/template identity, backend fingerprint, ordered A/B IDs, prediction/score hashes, completeness/failures, and timings. Rejected probes have null predicted A ID but retain genuine scores; failed/unavailable probes have null decision scores and explicit status. Best-candidate identity/rank can be recovered from the ordered score matrix by evaluation, without truth in predictions.

### Evaluation denominators

Join to immutable **test** intent/truth only. Validate all supplied IDs, ordered score coverage, policy/backend/package identity, and recompute summaries/decisions from scores to reject inconsistent predictions. Missing intended B records remain explicit outcomes; unknown/duplicate/foreign predictions fail validation. Never read raw images or rerun extraction.

| Quantity | Denominator and failure rule |
| --- | --- |
| Known correct/wrong/rejected, conditional | Original-known B probes with a valid B template and complete nonempty available-gallery score row; the three outcomes sum to one |
| Unknown FPIR, conditional | Original-unknown B probes with the same scorable-row rule |
| End-to-end known/unknown rates | Original intended known/unknown B counts; unscorable probes are a separate outcome, never presumed rejected |
| Accepted-link precision | Correct accepted / all accepted decisions; zero accepts gives null with reason |
| Rank-1, conditional | Known probes with complete rows **and their actual mate present**; rank uses the same stable opaque-ID tie order, before thresholding |
| Rank-1, original cohort | Correct rank-1 count / all intended known probes; missing mate/B/row remains a coverage failure |
| Pairwise FMR/FNMR | Accepted impostor / scored impostor pairs and rejected genuine / scored genuine pairs respectively; never substitute probe counts |

If A mate enrollment failed, B remains known. A complete row over other surviving A templates can still yield a wrong acceptance or rejection, counted as such; its true rank is unavailable. Record `mate_enrollment_failed` as a cross-cutting coverage flag, not an extra mutually exclusive decision category. Terminal original-probe outcomes are correct/wrong/rejected/unscorable. Missing B enrollment, missing prediction, incomplete scoring, and empty gallery receive explicit unscorable reasons.

Expose every rate as `{numerator, denominator, value, undefined_reason}`. No denominator yields null, never zero or NaN. Pairwise diagnostics use only actual scored template pairs, with unobserved/failed coverage reported separately. Test threshold sweeps reuse frozen scores and private evaluation truth only after primary decisions are fixed; label them descriptive and never feed them into calibration or primary metrics.

## 7. Consistency & Transactions

Use fresh UUID analysis/evaluation/report directories with `bundle`/guards and exact recursive file inventories. Snapshot stage requests before scientific work. Validate hashes/schema before no-replace publication; recheck collision/completion state **inside** the writer guard. Staging files without final manifests never establish completion. Preserve failed diagnostics separately without promoting a partial package as ready.

Calibration publishes first; finalization consumes its immutable decision receipt and the unchanged schema-1 test export. Blocked fitting has no ready package. Finalization of a usable but incomplete enrollment/support set marks coverage incomplete, allowing diagnostic linkage/evaluation while preserving nonzero overall status.

Link output is one atomic directory, including scores/predictions/manifest, avoiding the current scorer's CSV-before-metadata intermediate state becoming public completion. Seal evaluation against both immutable link-result identity and private run/enrollment identity. Report binds to one exact evaluation/calibration pair. Never modify upstream manifests to accommodate added outputs.

Readback checks saved request identity, current compatible tools, and every consumed/output file hash. Post-enrollment validation reads sealed enrollment artifacts, not current raw-source availability; it must not call Phase 3 `extract_run(...resume=True)`. A new threshold/config/input requires a new analysis/version. Existing Phase 3 extraction resume behavior stays unchanged. No automatic stale-guard deletion or interrupted-stage repair.

## 8. Caching Strategy

Retain Phase 2 resource and Phase 3 extraction caches. Phase 4 needs no shared score cache: a sealed score artifact is reusable only within matching stage readback. Calibration request identity includes restricted calibration template/truth hashes, backend/search recipe, method/target/fixed value; operational workers/offline flags are recorded but cannot change scientific selections.

Link identity includes package/policy/template hashes and scorer/search recipe; evaluation adds private intended truth/enrollment, exact link result, and metric recipe. Report adds aggregate inputs, rendering settings and Matplotlib/runtime version. Timing and timestamps are evidence, excluded from semantic cache keys. Any dependency mismatch requires a new output/version; never reuse predictions merely because opaque IDs happen to match.

## 9. Performance & Scalability Posture

Default matrices are only 3×3 calibration and 5×5 test. Continue verified timed single-pair BOZORTH3 and bounded workers. Do not introduce batch flags, ANN, a dense all-run matrix, or a performance target. Keep the ordered CSV contract and validate rows before taking maxima.

Extend scorer metadata compatibly with matching execution-window wall time and summed matcher-process durations, while retaining existing `elapsed_seconds`. Concurrent process durations may overlap and must not be presented as wall time. Total link time starts before package/runtime loading and ends after result publication; matching-only timing excludes loading, calibration, bootstrap and extraction. Record actual comparison count, successful comparisons, workers, template bytes and hardware/emulation; undefined/zero-duration throughput is null with reason.

Add Matplotlib through uv only when reporting consumes it; use a headless backend and project-local temporary rendering cache. No pandas/scikit-learn dependency is needed for these integer-count calculations. Plot byte identity across platforms is not promised; record rendering version and preserve published artifacts.

## 10. Failure Modes & Resilience

| Condition | Behavior |
| --- | --- |
| Missing public resources/prerequisites, offline miss | Existing Phase 2 remedy; no system installation or dataset substitution |
| Unsupported NIST/main/neural production request | Configuration failure before acquisition/run mutation |
| Missing usable calibration known/unknown support | Blocked calibration, diagnostic receipt, no learned/fallback threshold |
| Only conservative rejection is supported | Valid explicit reject-all result; zero accept precision remains undefined |
| Recorded enrollment losses with sufficient fitting support | Preserve original cohort/coverage, allow labeled conditional analysis, keep run incomplete |
| Corrupt calibration matrix/template or mismatched recipe | Block fit/package; never optimize over a silently reduced gallery |
| Invalid/uncalibrated package or incompatible NBIS runtime | Fail standalone link before decisions; no private-path recovery |
| Runtime pair failure or empty gallery | Probe unscorable, no partial-row acceptance; retain independent valid rows and incomplete status |
| Missing prediction for an intended B slot | Evaluation records original enrollment/scoring failure; no unknown/rejection fabrication |
| Duplicate/foreign predictions, bad hashes, inconsistent decisions | Reject evaluation as incompatible; preserve artifacts and diagnostic status |
| Collision, concurrent writer, interrupted publication | Guarded refusal/new version; existing completed results remain valid |

`run` stops dependent stages when no policy/package exists, but publishes available calibration/enrollment failure summaries and an aggregate blocked report. Where a valid package and bound incomplete link result exist, evaluation/reporting proceed with original denominators; final workflow exit remains nonzero. Reject-all alone is not a failure. Fixed sensitivity mode alone is not an incomplete run, but is never reported as fitted FPIR support.

## 11. Observability

Local stage manifests/logs report method/policy, empirical support/resolution, stage counts/paths/status, cache use, failed comparisons, coverage/exclusions, tie counts and timings. Separate private technical diagnostics from aggregate reports and public attack metadata. Do not log raw biometric/checkpoint contents or signed URLs.

Reports lead with quality/coverage and exact counts. For default smoke calibration, one unknown probe gives 100-percentage-point FPIR resolution; zero observed FPIR cannot establish 1% population performance. No hosted telemetry, feature flags or external issue tracker applies; implementation review and evidence remain repository-local.

## 12. Security & Privacy

Fitting receives a restricted calibration DTO; evaluation receives private truth; linkage accepts neither. Avoid importing run/truth loaders in the standalone linkage module. Verify fitting invariance using test-data sentinels, not only normal integration.

Keep source roots read-only and unused after enrollment. Public packages contain only opaque test records, templates, compatibility/decision metadata and hashes; no raw/source/calibration/truth references or public-seed-correlated ordering. Apply an exact recursive allowlist, including hidden directories, symlink ancestors and file link counts. Reports show aggregate protocol/provenance, fictional labels and failures without source IDs/paths or per-person outcomes. Private evaluation records never become report attachments automatically.

The isolation gate mounts only an installed wheel, copied schema-2 package, compatible NBIS tools and output directory with networking disabled. The linker cannot see `/workspace`, raw images, calibration artifacts or private truth. Templates remain sensitive biometric artifacts, not anonymized publication fixtures.

## 13. Testing Strategy

| Requirement | Criteria | Verification |
| --- | --- | --- |
| FR-001 | AC-001, AC-002, AC-003, AC-004, AC-005 | Restricted-fit sentinel tests; hand-computed gallery-max/FPIR versus pairwise examples; equality, ties, reject-all, fixed, missing-support and resolution cases |
| FR-002 | AC-006, AC-007, AC-008 | Schema-2 strictness/hash/hidden-entry audits; original schema-1/enrollment readback remains unchanged; copied-package checks |
| FR-003 | AC-009, AC-010, AC-011, AC-012 | Standalone boundary, stable rank decisions, no global assignment, incomplete rows, real zeros, empty/singleton and nonfinite/bad outputs |
| FR-004 | AC-013, AC-014, AC-015, AC-016 | Independent count tables; foreign/missing/duplicate predictions; failed A mate remains known; nulls, rank eligibility and pair/probe denominators |
| FR-005 | AC-017, AC-018, AC-019 | Parse Markdown/JSON and nonempty headless PNGs; descriptive sweep cannot alter chosen policy; aggregate privacy/timing audits |
| FR-006 | AC-020, AC-021, AC-022 | CLI/Python stage equivalence, acquisition/import/cache controls, explicit-false precedence, fail-fast unsupported requests and original regressions |
| FR-007 | AC-023, AC-024 | Tampering/downstream invalidation, guards/collision/interruption, fresh versions, strict readback, offline no-network and source preservation |
| FR-008 | AC-025, AC-026, AC-027 | Full quality/review gates; genuine run and isolated copied-package prediction parity; concise usage/platform/limitation evidence |

Synthetic tests block networking and need no NBIS or biometric assets. Hand-built score matrices must distinguish pairwise FMR from search FPIR, equal-threshold acceptance, wrong known acceptance from unknown FPIR, and unavailable data from rejection. Test that no calibration-core argument or callback can expose test scores/truth; changing those inputs cannot influence a fit.

Opt-in integration uses genuine FVC templates and a complete `run`, checks actual calibration decisions/support and parseable predictions/metrics/report/plots, then runs independent copied-package linkage in a wheel-only/network-disabled container. Compare ordered score-based decisions with the original invocation and evaluate those actual outputs afterward. Require coherent accounting, not perfect matching; investigate poor results without test tuning. Exercise independent post-enrollment stages with raw inputs unavailable. Existing Phase 2/3 integration remains separate and intact.

Implementation gates: locked uv sync, Ruff lint/format, ty, offline pytest, uv build/clean-wheel smoke, repository review, and work-item/requirements validation. Explicitly audit all 27 nested ACs and proof paths because installed traceability scripts inspect top-level AC records only. No implementation or real Phase 4 experiment has been executed by this design step.

## 14. Backwards Compatibility

Keep Phase 1 setup snapshots, resource catalogs/locks, frozen cohort/private entropy rules, schema-1 exports and enrollment hash/readback contracts. New analyses consume completed Phase 3 runs without altering them. Preparation/enrollment restrictions remain stage-specific and must not break existing bootstrap/doctor behavior.

Replacing run/calibrate/link/evaluate/report exit-3 placeholders is intentional. Post-enrollment services must not revalidate unavailable raw roots through generic configuration resolution; load sealed scientific settings and validate only relevant stage controls/tools. Optional new metadata fields on scorer results have defaults so existing result readers/tests remain compatible. Neural dependencies/GPU remain unnecessary. No data migration is required; invalid old/new schema combinations fail explicitly rather than being guessed.

## 15. Risks & Mitigations

- Calibrated finalization accidentally changes enrollment: separate directories/schemas and a regression that original enrollment hashes/readback remain valid.
- Test leakage through convenience context: pure restricted fitting inputs and a seal-before-test-read sequencing test.
- Failure accounting hides an absent mate: original-intent labels, explicit rank eligibility, and independently checked terminal outcome tables.
- Multiple analyses mix policies/results: content-bound receipts, explicit selection, ambiguity errors and immutable stage manifests.
- Tiny data encourages excessive precision: display integer support/resolution and separate descriptive sweeps from policy fitting.
- Resume/report scope grows: strict completed readback and direct stage calls; defer automatic repair, orchestration frameworks and advanced reporting.

## 16. Open Questions & Follow-ups

No blocking architecture questions remain. Layout/versioning, explicit runtime resolution, conservative threshold ties, reject-all serialization, and denominator semantics are decided above. Slice design may refine model names without changing boundaries.

Phase 5 adds local NIST support/person-level protocols; Phase 6 adds DeepPrint enrollment/comparison. Phase 7 can extend recovery, report completeness and larger-scale matching; Phase 8 converts validated services to Colab. Implementation outcomes and supported platforms are recorded in [execution.md](execution.md). Stage inventories/receipts are implemented in `protocol/stages.py`; descriptive sweeps use `descriptive_sweep.json` rather than CSV. Full-workflow receipts bind all saved stages and current compatible tools.

## 17. References

- [PRD](prd.md), [canonical requirements](requirements.yml), [roadmap](../../phases.md), and [linkage.md](../../../../linkage.md), sections 7–11 and 13.
- [Phase 3 design](../phase3/fdd.md) and [execution evidence](../phase3/execution.md).
- [Architecture](../../../../ARCHITECTURE.md), [design principles](../../../DESIGN.md), [core beliefs](../../../design-docs/core-beliefs.md), and [stack](../../../STACK.md).
- [Tooling](../../../TOOLING.md), [testing](../../../TESTING.md), [security](../../../SECURITY.md), [operations](../../../OPERATIONS.md), and [review](../../../CODEREVIEW.md).
