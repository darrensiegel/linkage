# Phase 6 — DeepPrint Integration and Backend Comparison - Delivery Plan

Scope and reference artifacts: [PRD](prd.md), [FDD](fdd.md), [canonical requirements](requirements.yml), [roadmap](../../phases.md), and [specification](../../../../linkage.md).

## Scope

Deliver production DeepPrint enrollment, exact template-only scoring, independent calibration/evaluation, and scientifically explicit NBIS comparisons through the existing dataset-agnostic pipeline. FVC and approved local NIST must switch using arguments/configuration alone. Preserve the completed Phase 5 implementation, protocols, private identities, historical artifacts and verified requirements.

Execute the seven internal phases below sequentially. Each phase includes focused verification before dependent changes. Collect actual implementation/genuine evidence in a new Phase 6 `execution.md`; planning does not claim those checks have run. No training, reconstruction, new dataset categories, ANN, accelerator certification, general recovery or Colab work is included.

## Clarifications & Default Assumptions

- Linux x86-64 CPU is the required initial DeepPrint platform. Identify emulation; other neural platforms/devices remain unverified and fail actionably.
- Reuse the pinned source/checkpoint and isolated worker environment from Phase 2, validating current local evidence before execution. No fresh upstream availability or model-quality claim follows from prior feasibility.
- Keep canonical preparation and schema-1 FVC/schema-2 main protocols unchanged. Backend addition binds the frozen protocol and identities without rewriting preparation configuration.
- `run --backend all` orchestrates both; individual stage commands select one backend. Standalone link dispatches from a validated package, not dataset configuration.
- Default neural batch/block/timeout controls follow FDD section 5 and remain tunable. Fixed thresholds must be backend-specific for a two-backend request.
- Common-successful comparison uses the FDD's explicit common-gallery/probe algorithm and unchanged calibration policies. Original-cohort coverage and failures remain primary evidence; paired gallery restriction changes the search problem.
- Data, tools, model and work roots are caller supplied. No sibling-directory discovery or developer path is added. Preserve accepted NIST restrictions and source bytes.
- Feature flags and hosted telemetry are absent. Record local counts, provenance, timings and failures without a new numerical performance target.

## Phase 1: Backend Contracts and Compatible Readers

**Goal:** Establish narrow backend interfaces and versioned internal views without changing NBIS scientific behavior.

**Tasks:**

- [x] Audit hardcoded NBIS types, markers, paths and guards across preparation, enrollment, cache, stage loading, calibration, exports, linkage, evaluation, reporting and orchestration. Record the affected boundaries in `execution.md`.
- [x] Add registry-owned enrollment/scoring resolution, backend descriptors and normalized enrollment/score views. Keep dataset dispatch in adapters and source parsing out of shared stages.
- [x] Adapt NBIS to the contracts while preserving per-pair BOZORTH3 calls, order, coordinates and fingerprints. Retain strict legacy readers rather than widening hashed old schemas in place.
- [x] Define backend-aware extraction/enrollment/score/workflow schemas and schema-3 DeepPrint export/package models per FDD. Preserve existing NBIS writers where specified.
- [x] Add validated runtime batch/block/timeout fields and backend-specific fixed thresholds, CLI precedence and legacy default omission for old configuration identities.

**Testing Tasks:**

- [x] Verify registry dispatch, unsupported backend/format rejection, normalized legacy readback, defaults/precedence and threshold ambiguity errors.
- [x] Read retained legacy fixture artifacts without byte changes; verify old scientific identities and NBIS behavior. Use synthetic metadata/fixtures, never committed biometric templates.
- [x] Run focused config, artifact, scoring and NBIS regression tests with `uv run pytest -m "not integration"` using affected test selectors identified during implementation; run Ruff and ty for changed contracts.

**Definition of Done:** Shared consumers have explicit backend-aware contracts with unchanged legacy behavior; no neural dependency enters ordinary CLI/NBIS imports.

**Gate A:** AC-001 and AC-017 have focused compatibility coverage; contract portions of AC-002, AC-006, AC-008 and AC-018 are ready for production wiring. Required baseline regressions pass.

**Dependencies:** Valid PRD/FDD and requirements; completed Phase 5 baseline.

**Parallelizable Work:** Legacy fixture inventory and configuration test drafting can be independent after interfaces settle. Registry, schemas and consumer changes use one sequential owner.

## Phase 2: Isolated Production Inference and Template Validation

**Goal:** Replace two-image feasibility assumptions with bounded production enrollment jobs and validated templates.

**Tasks:**

- [x] Implement schema-2 worker jobs/results with ordered opaque slot IDs, validated source hashes, CPU threads, bounded batches, timings and one terminal outcome per input. Preserve schema-1 feasibility through explicit tested adaptation.
- [x] Retain pinned source/checkpoint verification, restricted loading, locked environment and local-only inference. Resolve `auto` to verified CPU; reject unsupported devices before work.
- [x] Load the model once per job. Apply the inspected grayscale upstream padding/resizing helper without augmentation/contrast changes; document rectangular PNG/NIST geometry adaptation without dataset branches or new accuracy claims.
- [x] Handle per-image preprocessing errors, batch inference errors, model-load failure, worker crash and timeout according to the FDD. Parent validates complete unique mapping, contained independent output files and hashes before accepting output.
- [x] Add strict bounded non-pickle little-endian float32 `(512,)` validation, branch norms/combined norm tolerances, finite/nonzero checks and file/header/trailing-content guards. Preserve unrenormalized branch concatenation and raw dot semantics.

**Testing Tasks:**

- [x] Cover zero/one/many inputs, short final batches, order, duplicate/missing/malformed outcomes, mixed decode errors, failed batches, model failure, crash and timeout with fake workers/synthetic inputs.
- [x] Reject wrong dtype/shape, object arrays, oversized headers/files, trailing bytes, invalid norms/nonfinite/zero vectors and unsafe outputs.
- [x] Run focused offline worker/resource/template tests, including import isolation and no-network behavior. Ordinary tests must not download models or fabricate empirical embedding evidence.

**Definition of Done:** Production worker and parent contracts safely handle arbitrary slot counts, preserve genuine encoder semantics and never convert failure into a valid template.

**Gate B:** AC-003 through AC-006 have offline contract coverage. Actual upstream tensor/geometry and real inference validation remain mandatory at Gate G.

**Dependencies:** Gate A contracts; genuinely verified local assets are required only for opt-in real checks.

**Parallelizable Work:** Numeric-validation fixtures and worker failure fixtures may be drafted independently against fixed schemas; parent/worker protocol changes remain coordinated.

## Phase 3: Immutable Shared Enrollment and Success-Only Cache

**Goal:** Enroll either backend on one frozen run and add a second backend without regenerating scientific intent.

**Tasks:**

- [x] Generalize extraction/resource resolution, backend-specific start markers, attempt paths and manifests. Publish separate immutable outcomes and original uncalibrated exports.
- [x] Support explicit staged backend addition to an existing prepared run even if absent from preparation config; bind a separate execution request to the original protocol/slots/truth instead of modifying the sealed config.
- [x] Reuse shared slot traversal, source hash checks and adapter snapshot capabilities. Preserve NIST metadata/readback checks and FVC completed-workflow raw independence.
- [x] Generalize success-only cache keys to source/geometry/DPI, preprocessing, encoder/tools, worker/lock/environment and numeric recipe. Revalidate cached templates; send only uncached slots to production inference.
- [x] Keep intended membership, original known/unknown status and all failed enrollment slots. Add per-backend guards; preserve old outputs on conflicts and incomplete attempts.

**Testing Tasks:**

- [x] Parameterize shared enrollment services over FVC/NIST fixtures and backend providers; assert unchanged protocol, IDs, truth and preparation config bytes after backend addition.
- [x] Test success/cache/failure mixtures, second-backend independence, conflicting writers, missing mates, changed source/metadata and stale environment/recipe/cache bytes.
- [x] Verify partial outcomes are nonzero and immutable, with no implicit retry or zero templates; run focused enrollment/cache/source-integrity and legacy readback regressions.

**Definition of Done:** Both providers consume identical intended slots; successful cache reuse is safe and backend failures never reshape cohorts.

**Gate C:** AC-002, AC-007, AC-018 and enrollment portions of AC-019 pass; AC-001/AC-017 retain dual-dataset and legacy coverage.

**Dependencies:** Gates A–B.

**Parallelizable Work:** Source mutation and cache-key fixtures are independent after paths/descriptors stabilize. Publication and backend-addition behavior remain serial.

## Phase 4: Exact Neural Scoring, Calibration and Standalone Packages

**Goal:** Complete one DeepPrint scientific workflow with independent template-only linkage.

**Tasks:**

- [x] Implement bounded-block exact float32 dot-product scoring with stable probe/gallery CSV order, explicit failed comparisons and neutral score metadata. Keep neural inference dependencies out of scoring.
- [x] Extend strict package/export loaders and finalization through descriptor-owned validators. Emit schema-3 DeepPrint packages with only allowlisted opaque records/templates, compatibility metadata and sealed decision; uncalibrated exports remain unusable for attack.
- [x] Generalize calibration to backend-selected enrollment and calibration-only matrices. Preserve gallery-max FPIR fitting, deterministic ties, fixed/reject-all modes and sealing before test export access.
- [x] Generalize standalone link, evaluation and individual reports without dataset parsing. Preserve thresholds, search ordering, failure/undefined semantics and original denominators.
- [x] Record loading, matching and search timings plus actual template size and recipe; keep checkpoint/worker/source paths out of packages and public projections.

**Testing Tasks:**

- [x] Compare block scores to independent pair calculations across empty/one-record galleries, block boundaries, ties, finite negative scores and threshold edges. Record tolerances; investigate decision differences rather than rounding them away.
- [x] Test calibration isolation, per-backend policies/fixed thresholds, reject-all, malformed/incompatible packages, hidden files, unsafe links and private-field leakage.
- [x] Execute synthetic installed-package linkage without torch/model/images/truth and run existing NBIS linkage/calibration/evaluation regressions. Genuine parity is still Gate G.

**Definition of Done:** DeepPrint can produce a finalized package and coherent privately evaluated outputs using shared scientific logic; standalone scoring requires numeric templates only.

**Gate D:** AC-008 through AC-011 and individual-report portions of AC-015/AC-016 pass focused tests; AC-009 package isolation has offline evidence pending genuine proof.

**Dependencies:** Gate C and stable template/schema contracts.

**Parallelizable Work:** Score-matrix math fixtures and package safety fixtures can be independent; calibration/export access sequencing is integrated serially.

## Phase 5: Paired Comparison and Aggregate Reporting

**Goal:** Compare both analyses without hiding different coverage or changing policies using test outcomes.

**Tasks:**

- [x] Add `protocol/comparison.py` and the FDD service interface. Require identical prepared run/protocol/intended records/truth and validate both enrollment, decision, package, link and evaluation receipt chains.
- [x] Construct common successful gallery G and probe candidates P from enrolled opaque IDs. Keep originally known probes only when their intended mate is in G; retain original unknown status and explicitly count unavailable mates.
- [x] Restrict sealed score matrices to P×G by validated ID mapping. Exclude a probe from both paired views when either restricted matrix has a failed/missing comparison; keep original-cohort results and all exclusion counts.
- [x] Apply unchanged backend policies to the same paired support; never recalibrate on test subsets. Bind support algorithm/version, source matrices, receipts and policies in immutable comparison artifacts.
- [x] Render full-gallery versus paired fixed-policy metrics, denominators, undefined cases, coverage, achieved errors and gallery-size interpretation before timing tables. Keep support/per-record outcomes private and report no-support honestly.

**Testing Tasks:**

- [x] Hand-count different backend extraction failures, unavailable known mates, unknown probes, scoring failures, reduced gallery, ties, reject-all and empty support; assert identical paired IDs and unchanged policies.
- [x] Reject mismatched run/protocol/receipts, corrupt score mapping, stale artifacts and incomplete comparison requests without overwriting outputs.
- [x] Audit aggregate report projections/plots for private identifiers/paths and verify raw counts, calibration resolution and timing/cache labels.

**Definition of Done:** An auditable comparison reports both original coverage and identical paired support, with explicit fixed-policy limitations and no test-driven refitting.

**Gate E:** AC-012 through AC-016 have hand-counted scientific/privacy evidence; comparison failure/status portions of AC-019 pass.

**Dependencies:** Gate D and two validated backend analyses.

**Parallelizable Work:** Aggregate report fixtures can follow fixed comparison projections; support construction and policy evaluation remain one coordinated change.

## Phase 6: Public Orchestration, Documentation and Offline Gates

**Goal:** Expose complete shared commands and pass ordinary implementation/review gates before genuine validation.

**Tasks:**

- [x] Wire `run --backend nbis|deepprint|all` to one preparation and independent backend loops. Preserve available evidence when one blocks and seal versioned workflow receipts without rewriting historical `workflow.json`.
- [x] Wire individual stage selectors, package-owned standalone scorer dispatch, configurable batch/block/timeout controls and `compare` CLI per FDD. Ensure analysis/backend selectors agree and CLI overrides YAML.
- [x] Make completion status require every requested stage and intended coverage; resource `allow_partial` cannot convert scientific incompleteness or no-support into success.
- [x] Document equivalent caller-owned FVC/NIST configurations that switch with one config argument; document staged backend addition, returned paths, comparison support, verified CPU route and source/template restrictions.
- [x] Update affected repository contract docs to actual implemented behavior; retain Phase 5 evidence and clearly label Phase 7/8 deferrals. Perform scientific/privacy/coupling review and resolve findings.

**Testing Tasks:**

- [x] Parameterize public service/CLI tests across both datasets and backend choices, including adding a backend, missing assets, conflicting selectors, partial outcomes, offline operation and compatible readback.
- [x] Audit shared stages for dataset branches/raw filename parsing, encoder imports in base/scoring and developer-specific paths; audit old artifact/config hash compatibility.
- [x] Run `uv sync --locked --group dev`, `uv run ruff check .`, `uv run ruff format --check .`, `uv run ty check`, `uv run pytest -m "not integration"`, and `uv build` on the established Linux route. Record actual results and platform.

**Definition of Done:** Public workflows meet argument-only switching and honest status contracts; ordinary checks/build and required scientific/privacy review pass.

**Gate F:** AC-001, AC-002, AC-017 through AC-020 pass implementation-level review/tests; all earlier gates remain valid. Genuine criteria stay pending until Gate G.

**Dependencies:** Gates A–E.

**Parallelizable Work:** Documentation proofreading and review can be independent of check execution against fixed code; do not modify source while collecting final test evidence.

## Phase 7: Genuine Dual-Backend/Dataset Evidence and Final Reconciliation

**Goal:** Validate the shipped implementation on real inputs and prove independent neural linkage.

**Tasks:**

- [x] Validate available pinned resources, isolated CPU environment and caller-supplied data/tools/workspace paths. Record actual versions/hardware/emulation and source hashes; use read-only inputs and network-disabled execution after setup.
- [x] Declare/freeze a manageable approved NIST protocol from metadata before either backend's test scoring. Use the same frozen FVC protocol for both backends too. Cohort size is an explicit validation choice, never a product hardcode.
- [x] Run production NBIS and DeepPrint enrollment, independent calibration, linkage, private evaluation, reports and comparison on both datasets through shared commands/services. Record intended/enrolled/scorable counts, failures, thresholds/support, timings/cache state and limitations.
- [x] Verify actual upstream preprocessing/branch norms/dot semantics with genuine inference, including NIST PNG geometry. Investigate defects or poor results without tuning captures/thresholds on test matching outcomes; accuracy need not be perfect.
- [x] Copy finalized DeepPrint packages into separate installed-wheel containers exposing only package/output, with no network, raw/private/model/source/worker mounts. Compare actual scores/predictions with original linkage, recording tolerances and decision parity; evaluate isolated predictions privately afterward. Retain NBIS package-only regression evidence too.
- [x] Verify unchanged source hashes and all artifact bindings. Record aggregate commands/results and limitations in `execution.md`, keeping real manifests, identities, images, templates and signed URLs outside version control.
- [x] Resolve final scientific/privacy findings and rerun only checks justified by new changes. Attach real code/test/design/plan/execution proofs to canonical criteria and mark implementation verified only when all required evidence exists.

**Testing Tasks:**

- [x] Add opt-in `integration` tests using `FPLINK_RUN_INTEGRATION=1` plus explicit caller-supplied input/resource/workspace settings; document exact selectors/settings once implemented. Ordinary tests remain network/assets independent.
- [x] Execute genuine FVC and NIST two-backend integration and copied-package isolation with networking disabled. Check frozen person separation, calibration access, original/paired counts, source preservation, finite metrics and parseable reports.
- [x] Review all 22 criteria individually. Missing required real evidence or a blocked backend prevents full Phase 6 completion; record blockers honestly and leave affected criteria pending.

**Definition of Done:** Both genuine dataset/backend experiments and isolated DeepPrint predictions are recorded, source preservation and scientific/privacy review pass, and final implementation gates remain passing.

**Gate G:** AC-021 and AC-022 have genuine proofs; genuine portions of AC-003–AC-005, AC-009 and AC-015/AC-016 are satisfied. Every criterion has appropriate final evidence; no feasibility result substitutes for production integration.

**Dependencies:** Gate F, approved local data and genuine verified assets on the supported route. Availability of downloaded data alone is not experiment evidence.

**Parallelizable Work:** Independent real FVC/NIST validation may use separate immutable workspaces after code stabilizes. Package-only linkage follows finalization; private evaluation follows actual isolated predictions. Final proof/status reconciliation is sequential.

## Parallelization Notes

Execution defaults to sequential phases and gates; this plan does not request agent delegation. Independent test/documentation preparation is possible after relevant interfaces are fixed. Shared registry/schema/configuration/receipt changes require coordinated ownership. Never share mutable outputs between runs or collect definitive evidence against changing code.

## Phase Gate Summary

| Gate | Required evidence | Unlocks |
| --- | --- | --- |
| A | Backend contracts and strict legacy compatibility | Worker/enrollment integration |
| B | Bounded worker, numeric validation, failure isolation | Production enrollment |
| C | Same frozen intent, backend addition, success-only cache | Complete neural scientific stages |
| D | Exact scoring, calibration isolation, strict packages | Paired comparison |
| E | Hand-counted common support and honest aggregate reports | Public completion |
| F | Shared CLI, offline checks/build, scientific/privacy review | Final genuine validation |
| G | Real dual-dataset/backend experiments and isolated predictions | Phase 6 completion claim |

## Requirements Coverage and Proof Updates

| Requirement | Criteria | Primary delivery | Final evidence |
| --- | --- | --- | --- |
| FR-001 | AC-001, AC-002 | Phases 1, 3, 6 | Phase 7 shared real protocols/commands |
| FR-002 | AC-003, AC-004, AC-005 | Phase 2 | Phase 7 genuine inference/geometry |
| FR-003 | AC-006, AC-007 | Phases 2–3 | Phase 7 genuine enrollment/coverage |
| FR-004 | AC-008, AC-009 | Phase 4 | Phase 7 isolated installed-wheel linkage |
| FR-005 | AC-010, AC-011 | Phase 4 | Phase 7 sealed real analyses |
| FR-006 | AC-012, AC-013, AC-014 | Phase 5 | Phase 7 real paired/original reports |
| FR-007 | AC-015, AC-016 | Phases 4–5 | Phase 7 measured timings/report audit |
| FR-008 | AC-017, AC-018, AC-019 | Phases 1, 3, 6 | Phase 7 offline immutable execution |
| FR-009 | AC-020, AC-021, AC-022 | Phases 6–7 | Final checks, review and execution record |

All 22 criteria are verified with phase anchors, source/test references and actual execution evidence. Design/plan coverage alone was not used as implementation verification. Do not alter Phase 5 statuses/proofs.

Planning gates use installed `requirements_trace.py` actions `verify_plan`, `master_validate --stage plan_present`, then `validate_work_item.py --check plan`. Independently audit nested FR/AC IDs, references, phase gates and status because the installed verifier reads top-level ACs only. Document validation does not replace implementation/genuine gates.
