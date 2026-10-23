# Phase 4 — First Complete Linkage Experiment - Product Requirements Document

## 1. Overview

Complete the first genuine NBIS/FVC template-linkage experiment: calibration, standalone linkage, evaluation, basic reports, and end-to-end orchestration. Follow [roadmap Phase 4](../../phases.md) and [linkage.md](../../../../linkage.md), sections 7–11 and 13. The requested `current/phases.md` is absent; the roadmap is `docs/exec-plans/phases.md`.

## 2. Background & Problem Statement

Phases 1–3 provide configuration/resources, canonical FVC inventory, frozen cohorts/private truth, real NBIS enrollment/cache, and ordered BOZORTH3 scoring. Real evidence includes 16 successful enrollment slots and isolated 5×5 scoring. This proves feasibility, not linkage accuracy.

`run`, `calibrate`, `link`, `evaluate`, and `report` remain placeholders. `CalibrationConfig` already defines search-FPIR/fixed modes, but has no implementation. `ScoreConfig` and `load_export` accept only uncalibrated/null-threshold exports; completed enrollment manifests hash those files. Phase 4 needs a compatible, versioned route to calibrated packages without invalidating immutable enrollment history.

## 3. Goals & Non-Goals

### Goals

- Select a reproducible search threshold using calibration identities only; support explicit fixed-threshold sensitivity runs.
- Run linkage from compatible templates and calibrated scoring configuration alone.
- Evaluate against separate private truth with original-cohort failure accounting and explicit denominators.
- Deliver honest local reports/plots and a working NBIS/FVC `run` command, including public acquisition when required.

### Non-Goals

- NIST parsing/main protocols (Phase 5), DeepPrint production enrollment/comparison (Phase 6), or Colab conversion (Phase 8).
- General recovery/orchestration frameworks, comprehensive cross-stage resume, and extended research reporting (Phase 7).
- Test-set threshold tuning, runner-up margin rules, global one-to-one assignment, model training, reconstruction, ANN, or accuracy guarantees.

## 4. Users & Use Cases

- Researcher: run the public FVC smoke experiment, inspect true/false/rejected links, and understand its limits.
- Independent attacker simulation: receive a copied calibrated package and compatible NBIS tools, then link records without images, truth, or a run directory.
- Evaluator: compare frozen predictions with private truth and identify enrollment/scoring failures separately from decisions.

## 5. UX / UI Requirements

Make `run`, `calibrate --run-dir ... --backend nbis`, `link --attack-dir ... --output ...`, `evaluate --run-dir ... --predictions ...`, and `report --run-dir ...` operational. Preserve explicit CLI precedence, clear stage/artifact locations, offline controls, and actionable nonzero failure/partial statuses. Standalone link may use explicitly supplied compatible NBIS tools, but must not discover them through private run state. Return the finalized attack-package path for copying/linkage.

Show empirical calibration support, reject-all outcomes, fixed versus learned thresholds, coverage, and undefined metrics plainly. Reports lead with counts/results/limitations before timing. Reject unsupported NIST/DeepPrint production requests before mutations. No website or notebook is added here.

## 6. Functional Requirements

Requirements are found in requirements.yml

## 7. Acceptance Criteria (Testable)

Requirements are found in requirements.yml

## 8. Non-Functional Requirements

Keep source data, frozen protocols/truth, completed enrollment, and prior results immutable. Validate schemas, compatibility, hashes, contained references, and score ordering before use; publish new stage outputs atomically/versioned. Never turn missing/corrupt inputs or failed scores into valid negative matches. Record actual timing/hardware without a performance target. No hosted telemetry or extra service is needed.

Templates remain biometric artifacts. Reports and attack packages must omit source identities/paths, secrets, and private truth; fictional service labels never describe actual contributors. No test-derived value may influence the selected calibration threshold.

## 9. Data, Interfaces & Dependencies

Reuse `AppConfig`, Phase 3 run/enrollment manifests, private calibration records/truth, `NbisBackend.score_matrix`, typed template references, export allowlists, and safe publication helpers. Keep stage/scientific services callable directly from Python for later Colab use.

Persist calibration decisions/support/provenance, a versioned calibrated test package, predictions, metrics, failures/timings, `report.md`, and score-distribution/threshold-tradeoff plots. Predictions use the specification fields: `b_record_id`, nullable `predicted_a_record_id`, nullable `best_score`/`runner_up_score`, threshold policy, `accepted`, and `scoring_status`; they contain no truth. Reject-all must have an explicit JSON-safe representation. Evaluations bind to exact protocol/enrollment/package/prediction fingerprints.

Use existing Python 3.11/Pydantic/Typer/uv tooling and Matplotlib for plots, adding consumed dependencies through uv. NumPy or scientific libraries are optional implementation choices only where consumed; neural dependencies stay isolated. Layouts, schemas, tie details, and backward-compatible export evolution belong in the FDD.

## 10. Repository & Platform Considerations

Follow [architecture](../../../../ARCHITECTURE.md), [stack](../../../STACK.md), [tooling](../../../TOOLING.md), [testing](../../../TESTING.md), [security](../../../SECURITY.md), and [operations](../../../OPERATIONS.md). Keep Phase 1–3 commands/contracts and safe managed inputs working. Finalize calibrated artifacts separately from completed uncalibrated exports; never rewrite files covered by the enrollment manifest.

Linux CPU is the verified NBIS route; distinguish Docker emulation from native execution. No new GPU/native macOS claim is required. Repository-local work items remain the tracker; implementation review is required by harness.yml/docs/CODEREVIEW.md.

## 11. Feature Flagging, Rollout & Migration

No feature flags present in this work item

## 12. Telemetry & Success Metrics

Use local evidence only: a genuine FVC run reaching calibration, isolated linkage, evaluation, and a report; exact metric counts/denominators; unchanged scientific inputs; and reproducible decisions on the same frozen artifacts. Perfect matching is not acceptance.

Default calibration has two known and one unknown probe; the unknown empirical FPIR resolution is 100 percentage points. A zero observed error cannot establish population FPIR of 1%. Report FVC results as exploratory finger-level evidence, without person-level, NIST, cross-vendor, or legal conclusions.

## 13. Risks & Mitigations

- Calibration/test leakage: restrict fitting inputs to the private calibration split; freeze decisions before test scoring; isolate descriptive test sweeps.
- Broken standalone boundary: test a copied finalized package with no source/private/run mounts, using supplied tools only.
- Failure-driven cohort changes: join predictions to immutable intended truth; missing A mates remain original-known probes, never unknowns.
- Unsupported threshold or tiny counts: allow reject-all, expose empirical resolution, and block unsupported fitting rather than fabricate support.
- Stale artifacts or schema evolution: validate exact upstream fingerprints and preserve previous stage versions and enrollment readback.

## 14. Open Questions & Assumptions

### Open Questions

No blocking product questions. The FDD must resolve calibrated export version/layout, tool-resolution controls for standalone link, threshold/reject-all serialization, deterministic threshold ties, and stage fingerprint/readback rules.

### Assumptions

- Scope is FVC smoke mode and NBIS CPU; existing frozen 4/6-finger cohorts and private ID randomness remain intact.
- Default fitting targets empirical unknown-probe search FPIR ≤1%, maximizing correct known-probe accepted identification under that constraint. Search uses complete gallery maxima, not pairwise FMR; rank ties use stable opaque-ID ordering.
- Search fitting requires a usable gallery and scorable known/unknown calibration probes. Missing support is blocked; fixed-threshold mode must be explicit and labeled as uncalibrated sensitivity analysis.
- Enrollment/scoring failures do not suppress diagnostics/evaluation when safely possible, but the overall run remains incomplete/nonzero. `allow_partial` must not silently turn failed records into full scientific success.
- General interrupted-stage repair is deferred. Strict matching-fingerprint readback/versioned new outputs are sufficient here; completed results are never silently replaced.

## 15. QA Plan

Use hand-built score matrices and independent count calculations for calibration/search, correct/wrong/rejected outcomes, ties, equality at threshold, reject-all, no-mate probes, failed mates, empty/singleton galleries, invalid scores, and zero denominators. Test that changing test truth/scores cannot affect fitting, and that output ordering/opaque IDs cannot leak pairings.

Preserve Phase 1–3 regressions. Test stale/incompatible predictions, immutable publication, supported configuration/CLI overrides, and offline resource behavior. Run repository lint/format/type/test/build and implementation review gates. Genuine integration stays opt-in; ordinary tests use synthetic fixtures and block networking.

Opt-in integration must run the complete genuine NBIS/FVC workflow, then link a copied finalized package in isolation without raw/private/run data, evaluate its actual predictions, and produce parseable metrics/report/plots. Record real outcomes/platform/resources; investigate poor matching without tuning on test identities. Documentation validation does not claim implementation or real integration success.

## 16. Definition of Done

- [x] PRD scope, scientific constraints, phase boundaries, and assumptions documented.
- [x] Canonical requirements captured and structurally validated.
- [x] PRD validation passes.
- [x] Operational stages, isolated genuine linkage, failure-aware metrics/reports, review, and criterion proofs completed; see [execution.md](execution.md).
