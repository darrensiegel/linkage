# Phase 4 — First Complete Linkage Experiment - Delivery Plan

References: [PRD](prd.md), [FDD](fdd.md), [canonical requirements](requirements.yml), and [roadmap](../../phases.md). These six implementation phases are internal to roadmap Phase 4.

## Scope

Complete calibration, separately finalized attack packages, standalone NBIS linkage, truth-separated evaluation, basic reports/plots, and the NBIS/FVC `run` workflow. Reuse existing acquisition, frozen cohorts, enrollment, and real scoring; preserve Phase 1–3 contracts and artifacts.

Exclude NIST/main protocols, neural production integration, Colab, generalized recovery, batch matcher investigation, margins/global assignment, model training, and accuracy guarantees.

## Clarifications & Default Assumptions

- Follow FDD schemas/layouts and Python 3.11/uv tooling. Add Matplotlib through uv when reporting consumes it; do not add unused metric libraries or neural dependencies.
- Calibration fits only its restricted calibration projection. Seal its decision before reading the test export for finalization; test scores/truth cannot affect fitting.
- Search uses full available-gallery maxima, `score >= threshold`, stable ascending opaque-ID rank ties, and the FDD conservative threshold tie rule. Tagged reject-all is valid and JSON-safe; fixed mode is explicit sensitivity analysis, never fallback from a blocked fit.
- Default calibration has 2 intended known/1 unknown probes. One usable unknown means FPIR resolution of 100 percentage points; zero observed error cannot establish population FPIR of 1%.
- Recorded enrollment losses may permit labeled conditional analysis when support remains; corrupt/incomplete required calibration scores block fitting. Missing support is blocked, not reject-all. Preserve incomplete/nonzero overall status despite useful diagnostics.
- Schema-1 uncalibrated exports and enrollment manifests remain unchanged. Finalize a separate schema-2 package under a fresh analysis directory; return its explicit path. Public seeds must not reconstruct IDs, fictional names, or paired ordering.
- Post-enrollment stages validate sealed artifacts without raw-image availability or calling extraction resume. Standalone link uses only a copied package and compatible explicit/PATH-visible NBIS tools, with no workspace/catalog lookup or networking.
- Strict readback requires explicit selectors and matching fingerprints. New settings/results require a fresh version; no latest-result guessing, silent overwrite, stale-guard deletion, or automatic interrupted-stage repair.
- Repository review is required. Keep progress, evidence, and blockers in this local work item; no flags, hosted telemetry, external tracker, or performance target applies.

## Phase 1: Search Semantics and Stage Integrity Foundation

- Goal: Establish shared decision rules and safe post-enrollment readback before fitting or linking.
- Tasks:
  - [x] Add typed ordered-score, probe-summary, prediction, and tagged decision-policy contracts in `protocol/search.py`; reject extra fields, nonfinite/invalid NBIS scores, duplicate IDs, shape/order gaps, and incomplete maxima.
  - [x] Implement stable score/opaque-ID ranking, runner-up/tie summaries, finite-threshold application, reject-all, and explicit empty/unavailable outcomes as pure functions.
  - [x] Add a read-only enrollment loader that validates prepared/enrollment manifests and private calibration/test artifact identities without checking current raw roots or invoking `extract_run(...resume=True)`.
  - [x] Extend `artifacts.py` narrowly for exact stage-file inventories, typed requests/receipts, guarded no-replace publication, and fingerprint-matching readback. Preserve generic Phase 2/3 behavior.
- Testing Tasks:
  - [x] Use hand-built matrices for equality, genuine zero, stable ties, wrong candidates, empty/singleton galleries, reject-all, incomplete rows, and malformed/duplicate/order-mismatched inputs.
  - [x] Deny raw-root access during enrollment readback; inject tampering, hidden files, symlinks, collision/interruption, and publication races. Recheck completion inside writer guards before mutations.
  - Commands: `uv run pytest tests/test_search.py tests/test_phase4_artifacts.py tests/test_artifacts.py tests/test_enrollment.py tests/test_nbis_scoring.py -q` (new filenames are implementation targets).
- Definition of Done: Shared decisions support AC-003, AC-010, AC-011, AC-012; integrity/readback foundations support AC-007, AC-023, AC-024 without breaking existing enrollment.
- Gate A: Hand-computed decisions and unavailable/failure states are correct, and sealed enrollment is readable without raw images while tampering/publication conflicts fail safely.
- Dependencies: Existing Phase 3 models/artifacts/scorer and approved PRD/FDD; no external resources required for this gate.
- Parallelizable Work: Pure decision fixtures and artifact adversarial tests are independent after contracts stabilize; serialize shared artifact/model edits.

## Phase 2: Calibration and Separate Package Finalization

- Goal: Publish defensible calibration receipts and compatible ready packages without touching completed enrollment.
- Tasks:
  - [x] Implement restricted `CalibrationInput`, pure `fit_threshold`, and decision/support models in `protocol/calibration.py`; include only calibration templates/truth and calibration-specific scientific fingerprints.
  - [x] Evaluate all distinct gallery-maximum thresholds plus reject-all, maximizing correct known acceptances under empirical unknown FPIR; apply deterministic conservative ties and unrounded count-based eligibility.
  - [x] Implement usable-support/coverage accounting, blocked missing-support/corrupt-score outcomes, empirical resolution, and explicit finite fixed-threshold sensitivity mode. Never switch method automatically or relabel failed known mates as unknown.
  - [x] Implement `calibrate_run` with effective calibration/runtime overrides, private request/input/scores, sealed decision receipt, and new analysis directory. Validate run-wide integrity outside the restricted fitting core.
  - [x] Add schema-2 package builder/loader in `protocol/attack.py`; copy test records/templates only after the decision is sealed. Carry policy/origin, compatibility, test completeness, record/template hashes, and package identity through an exact recursive allowlist.
  - [x] Wire `calibrate` with documented method/target/fixed threshold and analysis/readback controls; return analysis and ready-package paths. Preserve schema-1 `ScoreConfig`/`load_export` and original enrollment readback.
- Testing Tasks:
  - [x] Independently calculate gallery-max versus pairwise-FMR examples, candidate boundaries, target equality, conservative ties, reject-all, fixed negative/invalid thresholds, absent known/unknown support, and tiny-sample resolution.
  - [x] Use sentinel test data/accessors to prove fitting cannot read test scores/truth; identical restricted inputs yield the same decision despite changed test context. Verify seal-before-test-read sequencing.
  - [x] Test recorded enrollment failures versus corrupt published scores, complete/incomplete/blocked propagation, package hashes/schema rejection, copied-file independence, hidden sidecars/links, no source/calibration/private fields, and unchanged original enrollment hashes/readback.
  - Commands: `uv run pytest tests/test_calibration.py tests/test_attack_package.py tests/test_phase4_cli.py tests/test_attack_export.py tests/test_enrollment.py -q`.
- Definition of Done: FR-001 / AC-001, AC-002, AC-003, AC-004, AC-005 and FR-002 / AC-006, AC-007, AC-008 have synthetic calibration/finalization evidence; stage compatibility supports AC-021, AC-023.
- Gate B: No usable policy is fabricated for unsupported fitting; a valid policy produces a separate strict package, with calibration isolation and Phase 3 integrity proven. Reject-all is a successful conservative policy, not a support failure.
- Dependencies: Gate A and validated calibration enrollment; real backend scoring reuses existing `NbisBackend`.
- Parallelizable Work: Pure fitting fixtures and schema/allowlist tests are independent; serialize calibration/package publication and shared CLI changes.

## Phase 3: Standalone Template-Only Linkage

- Goal: Produce actual decisions from a copied finalized package with no run-private dependencies.
- Tasks:
  - [x] Implement `protocol/linkage.py` with package-only inputs, `LinkRuntime`, and explicit-bin/PATH runtime resolution. Require all compatibility tools from one directory; never search a private catalog, download, or install.
  - [x] Score each exported B against every exported A using genuine BOZORTH3 and Phase 1 decision functions; no names/truth, global assignment, margins, or partial-row acceptance.
  - [x] Publish predictions, ordered score CSV/metadata, failures, and a content-bound result manifest atomically as one fresh directory. Preserve null predicted IDs on rejection and explicit unavailable/failed status instead of invented scores.
  - [x] Extend scorer timing metadata compatibly to distinguish matching execution-window wall time, summed overlapping process durations, and full loading/search/output time; record workers and actual comparison counts.
  - [x] Wire `link --attack-dir --output` with explicit `--nbis-bin-dir`, workers/offline/readback controls. Keep linkage imports independent of run/truth/enrollment loaders.
- Testing Tasks:
  - [x] Verify stable ties/equality/reject-all, repeated A winners without forced one-to-one assignment, complete B prediction coverage, null runner-up on singleton, valid zero scores, empty gallery, corrupt/missing templates, timeout and failed-pair propagation.
  - [x] Check explicit/PATH/mixed tool resolution, incompatible fingerprints, unsupported/uncalibrated schema rejection, exact prediction/score bindings, no networking/install, atomic result publication, and readback only on matching inputs.
  - [x] Establish the copied-package isolation harness; run an early opt-in genuine link if finalized assets exist, recording a precise blocker otherwise. No real success is inferred from synthetic or Phase 3-only scoring evidence.
  - Commands: `uv run pytest tests/test_linkage.py tests/test_attack_package.py tests/test_nbis_scoring.py tests/test_phase4_cli.py -q`; record the actual early real-link command when available.
- Definition of Done: FR-003 / AC-009, AC-010, AC-011, AC-012 work at the service/CLI boundary; timing supports AC-019, with full genuine isolation reserved for Gate F.
- Gate C: A copied package plus supplied tools is sufficient; no forbidden context reaches linkage, and missing/partial scores cannot produce a successful acceptance.
- Dependencies: Gates A–B and the existing genuine NBIS scoring contract. No new batch API is assumed.
- Parallelizable Work: Synthetic decision/failure fixtures, tool-resolution tests, and isolation setup are independent; serialize backend timing/CLI edits and result writes.

## Phase 4: Truth-Separated Evaluation and Failure Accounting

- Goal: Validate actual predictions and compute transparent metrics on the original intended cohort.
- Tasks:
  - [x] Implement `protocol/evaluation.py` with exact run/enrollment/package/link identity checks, explicit analysis selection, and private test truth joins after linkage. Reject ambiguous, foreign, duplicate, stale, or internally inconsistent results; require sibling manifest/scores for CSV inputs.
  - [x] Recompute score summaries/decisions to validate predictions; retain missing intended B records as visible enrollment/scoring outcomes rather than dropping them.
  - [x] Implement raw count/denominator/null-reason metrics for known correct/wrong/rejected linkage, unknown FPIR, precision, conditional/original-cohort rank-1, and separately labeled pairwise FMR/FNMR.
  - [x] Preserve original known/unknown membership when mates fail. Compute true ranks privately; missing mates have unavailable rank, and mate-enrollment failure is a cross-cutting flag rather than a second terminal decision outcome.
  - [x] Publish versioned metrics/private outcomes and a descriptive-only test threshold sweep after policy/predictions are frozen. Wire `evaluate` and strict compatible readback without raw-source access.
- Testing Tasks:
  - [x] Use independent count tables for correct/wrong/rejected known probes, unknown acceptance, failed A mate/B enrollment, absent prediction, incomplete row, empty gallery, rank ties, and no accepts/zero denominators.
  - [x] Verify conditional known decision proportions sum to one; original-cohort views retain unscorable counts; a failed known mate is never an unknown false positive. Pair/probe denominators and rank eligibility must remain distinct.
  - [x] Inject foreign IDs, duplicate rows, mismatched package/policy/protocol, tampered scores, ambiguous analyses and bare/unbound CSVs. Verify descriptive sweeps leave policy, predictions and primary metrics unchanged.
  - Commands: `uv run pytest tests/test_evaluation.py tests/test_linkage.py tests/test_phase4_artifacts.py tests/test_phase4_cli.py -q`.
- Definition of Done: FR-004 / AC-013, AC-014, AC-015, AC-016 and descriptive-sweep AC-018 have hand-checked evidence; provenance checks support AC-023.
- Gate D: Every intended B record has an honest terminal outcome or explicit failure reason, undefined rates are null with reasons, and truth never flows back to fitting/linkage.
- Dependencies: Gates A–C and bound ordered scores/predictions; private intended truth remains outside public packages/results.
- Parallelizable Work: Pure metric/count fixtures and provenance adversarial tests can proceed independently after contracts stabilize; serialize evaluation publication.

## Phase 5: Basic Reports, Plots, and Local Observability

- Goal: Present results, empirical support, coverage and limitations before timing, without exposing private data.
- Tasks:
  - [x] Implement `reporting.py` from explicit aggregate calibration/evaluation projections; generate `report.md`, score distributions and threshold-tradeoff plots under a sealed report version.
  - [x] Add consumed Matplotlib dependency with uv/lock update; use headless rendering and project-local temporary cache. No unused scientific framework or neural dependency.
  - [x] Show policy origin/value or reject-all, default tiny-FVC support/resolution, realized protocol/prevalence, exact counts/denominators/null reasons, failures/exclusions and descriptive-only sweep labels. No population/low-error claims from zero observed errors.
  - [x] Combine actual recorded extraction/cache, matching, loading/search, template-byte and runtime/hardware evidence, distinguishing process sums from wall time and acquisition/build from enrollment/attack.
  - [x] Wire `report` with explicit analysis/evaluation selection and readback. Support clearly blocked diagnostic reports without inventing predictions or metric support when calibration cannot publish a policy.
- Testing Tasks:
  - [x] Parse report Markdown/JSON and verify headless PNG outputs, correct labels/counts/null explanations, quality-before-speed order, calibration/fixed/reject-all and blocked cases, and immutable input/output hashes.
  - [x] Recursively audit exported report material for source paths/IDs, raw/private truth, calibration populations and secrets; private per-probe outcomes must not become attachments.
  - [x] Check timing/throughput units and work counts, overlapping workers, zero-duration/empty-input nulls, and changed plotting settings/version requiring a new report identity.
  - Commands: `uv run pytest tests/test_reporting.py tests/test_evaluation.py tests/test_phase4_cli.py -q`, then locked setup/lint/type checks after dependency resolution.
- Definition of Done: FR-005 / AC-017, AC-018, AC-019 have report/privacy/timing evidence; report stage usability supports AC-021.
- Gate E: Reports are valid aggregate projections with honest scientific and timing interpretation, including failures/blocked states, and cannot alter the frozen selected policy.
- Dependencies: Gate D metrics/sweep and Gate B calibration evidence; rendering consumes no raw data or per-person context.
- Parallelizable Work: Aggregate fixtures, privacy audits and plot assertions can proceed independently; serialize dependency-lock and report publication changes.

## Phase 6: Complete Run, Genuine Isolation, and Handoff

- Goal: Deliver the full public workflow and close every criterion with actual evidence.
- Tasks:
  - [x] Implement direct sequencing in `experiment.py`: resolve/validate → acquire/import → prepare/enroll → calibrate/finalize → standalone link → evaluate → report, returning exact run/analysis/package/result paths and terminal status.
  - [x] Wire `run` and remaining stage selectors/strict readback. Save effective requests separately from frozen configuration; reject unsupported NIST/main/DeepPrint requests before mutations and resume without required selectors. Never silently pick latest results or retry interrupted work.
  - [x] Preserve diagnostics and safe conditional evaluation on incomplete enrollment/scoring; stop dependent work when no valid policy/package exists. Publish blocked/incomplete workflow summaries and never let `allow_partial` mask failed scientific coverage.
  - [x] Add opt-in `tests/test_phase4_integration.py` for a genuine complete FVC/NBIS run; preserve earlier integration selections. Exercise missing-resource acquisition through existing services and prepared-resource offline reuse without changing source data.
  - [x] In a separate network-disabled clean-wheel container, mount only a copied schema-2 package, compatible NBIS tools and output directory. Run actual `link`; compare its scores/decisions with the original run, then evaluate those actual results privately afterward.
  - [x] Update concise README/context/work-item docs with tested full/separate-stage commands, tool resolution, finalized versus enrollment-only paths, fixed/reject-all support, failure denominators, strict readback and real platform limits.
  - [x] Run repository review, resolve findings, synchronize implementation drift, and promote all 8 FR / 27 AC statuses only with actual proof paths. Complete installed harness gates plus explicit nested audits.
- Testing Tasks:
  - [x] Verify CLI/Python equivalence and precedence, explicit false values, online/local imports/offline misses, stage/runtime statuses, existing Phase 1–3 tests, source preservation, and enrollment readback after Phase 4 analyses.
  - [x] Run the required toolchain below, clean-wheel/packaging checks and ignore/provenance/privacy audits. Record coverage honestly without a percentage threshold.
  - [x] Record genuine calibration counts/threshold/support, all intended/realized outcomes/failures, bound predictions/metrics/report/plots, versions/hashes, hardware/emulation and timings. Independently check metric counts and isolated prediction parity. Poor accuracy or valid reject-all is not failure; absent genuine evidence is not success.
  - Commands: `uv run pytest -m "not integration"`; with explicit opt-in/local resources, `uv run pytest tests/test_phase4_integration.py -m integration -q`. Document the actual integration selection variables when implemented; do not change existing defaults silently.
- Definition of Done: FR-006 / AC-020, AC-021, AC-022; FR-007 / AC-023, AC-024; and FR-008 / AC-025, AC-026, AC-027 have evidence, with all prior criteria audited against actual outcomes.
- Gate F: Required checks/review/validation pass; a complete genuine NBIS/FVC workflow and independent copied-package linkage produce bound, honest metrics/reporting. If assets/platform prevent this, retain specific blocker evidence and leave AC-026/implementation completion open.
- Dependencies: Gates A–E and genuine FVC/NBIS resources. Earlier 16-slot enrollment/score feasibility does not establish complete Phase 4 acceptance.
- Parallelizable Work: Documentation and proof audits may proceed against stable outputs. Final verification/review uses one completed source state; serialize real workspace and package publication.

## Parallelization Notes

Execute gates in dependency order. Pure matrix/count fixtures, artifact attacks, runtime-resolution tests, and aggregate report fixtures may proceed independently once their contracts are fixed; multiple agents are not required. Keep tests, progress and failure/security checks with each phase. Serialize shared config/CLI/models, dependency locks, resource mutations and stage publications. Never share private test context with the fitting/linkage implementation for convenience.

## Phase Gate Summary

| Gate | Required outcome |
| --- | --- |
| A — Decisions/integrity | Hand-checked search policies and safe raw-independent enrollment readback |
| B — Calibration/finalization | Calibration-only fit or honest blocker; separate schema-2 package without altering enrollment |
| C — Standalone linkage | Package/tools-only genuine scoring contract, deterministic decisions and explicit failures |
| D — Evaluation | Original-cohort accounting, private ranks, distinct pair/probe denominators and null reasons |
| E — Reporting | Aggregate Markdown/plots, descriptive-only sweep, truthful support/coverage/timing |
| F — Complete experiment | Genuine full run and isolated prediction parity, passing toolchain/review, complete proof audit |

Required implementation checks from [tooling](../../../TOOLING.md):

```bash
uv sync --locked --group dev
uv run ruff check .
uv run ruff format --check .
uv run ty check
uv run pytest -m "not integration"
uv build
```

Run installed harness `validate_work_item.py --check all` before/after development and requirements FDD/plan/implementation gates at the relevant stage. Installed scripts are under `/Users/darren/.local/share/harness/skills/`. Their top-level-only AC traversal misses this canonical nested schema: explicitly check all 27 IDs, statuses, mappings and proof paths. For implementation scans in this Git-less workspace, reuse the bounded temporary Git mirror approach from Phases 1–3 rather than scanning filesystem root.

All six phases and gates are complete; actual commands/results and review closure are in [execution.md](execution.md). Stage sealing lives in `protocol/stages.py`; descriptive sweeps use JSON. Detailed proof paths are in `requirements.yml`.
