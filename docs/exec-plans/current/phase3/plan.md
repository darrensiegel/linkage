# Phase 3 — Dataset Preparation and Enrollment - Delivery Plan

Scope and reference artifacts: [PRD](prd.md), [FDD](fdd.md), [canonical requirements](requirements.yml), and [roadmap](../../phases.md). The six phases below are internal to roadmap Phase 3.

## Scope

Deliver canonical FVC inventory, frozen smoke cohorts, fictional databases/private truth, real NBIS enrollment, and reusable template-only scoring. Make `datasets inspect`, `prepare`, and NBIS `extract` operational. Preserve Phase 1/2 behavior and hand Phase 4 explicitly uncalibrated artifacts.

Exclude thresholds, linkage decisions, evaluation/reports, complete `run` orchestration, NIST parsing, DeepPrint enrollment, generalized resume, and Colab conversion.

## Clarifications & Default Assumptions

- Use the FDD contracts/layouts and Python 3.11/uv toolchain. Existing stdlib CSV/JSON, Pydantic, and Pillow suffice; add dependencies only when consumed.
- Default smoke protocol selects 4 calibration fingers (2 overlap/1 A-only/1 B-only) and 6 test fingers (4/1/1): 16 enrollment slots, 6 calibration and 10 test. FVC identities are fingers, not people.
- Selection is pure, seeded, versioned, and backend-independent. Distinct impressions and globally unique selected hashes are mandatory. Explicit valid smoke counts may reduce cohorts; main-mode fractions are inactive and recorded, never silently applied.
- Inspection diagnoses incomplete external roots without falsely registering them as valid Phase 2 resources. Managed workspace inputs still require validated catalog ownership; unsafe paths never gain a bypass.
- Prepare freezes intent before extraction. Enrollment failure never changes memberships or denominators. One published NBIS attempt per run; `--resume` validates/reopens a published result without retrying failures. New attempts use a new run and validated successful cache entries.
- Scoring uses checked single-pair BOZORTH3 as the baseline. No unverified batch flags or extra scoring CLI. Attack exports contain successful test records only, with null threshold and explicit uncalibrated/completeness status.
- No flags, hosted telemetry, external issue tracker, or throughput target applies. Keep local progress/evidence in this work item; run repository review after tests pass.

## Phase 1: Canonical Inventory and Safe Inspection

- Goal: Produce deterministic typed capture records and useful diagnostics without enrollment.
- Tasks:
  - [x] Add `datasets/manifest.py` capture/rejection/result models, fixed CSV headers, null/provenance round trips, and deterministic content fingerprints.
  - [x] Add a non-following DB1_B scan to `datasets/fvc.py`: qualified IDs, documented geometry/DPI, missing expected keys, duplicate-group rejection, unsafe/unsupported capture diagnostics, and separate notice handling. Preserve strict Phase 2 fetch validation.
  - [x] Factor minimal public source/conflict/managed-input preflight helpers; reuse Phase 2 acquisition when needed without calling `workspace init` on managed data.
  - [x] Establish safe staged inspection publication in `artifacts.py`; save effective settings and summaries beneath `cache/inventory/<id>/`.
  - [x] Wire `datasets inspect` with phase-specific unsupported-setting checks and diagnostic exit semantics; no protocol, run, backend installation, or inference.
- Testing Tasks:
  - [x] Use synthetic images with distinct content; cover all canonical fields/nulls, 80-image counts, duplicate IDs/hashes, malformed names, incompatible/missing DPI, unreadable files, notices, traversal/links, and incomplete external roots.
  - [x] Verify traversal-order independence, source immutability, local/offline selection, source conflicts, cache corruption, managed-input ownership, and no backend calls. Preserve Phase 2 resource acceptance semantics.
  - Commands: `uv run pytest tests/test_inventory.py tests/test_fvc_resources.py tests/test_resources.py tests/test_resource_cli.py -q` (serialization tests are included in inventory tests).
- Definition of Done: FR-001 / AC-001, AC-002, AC-003, AC-004 have passing synthetic inventory/inspection checks; safe source/publication foundations support AC-022 and AC-023.
- Gate A: A complete fixture yields 80 captures/10 fingers/8 impressions, malformed inputs are diagnosable, and inspection cannot enroll or silently change source partitions.
- Dependencies: Existing Phase 1 configuration and Phase 2 resource services; approved PRD/FDD.
- Parallelizable Work: Serialization and adversarial inventory fixtures are independent of scanner internals; serialize shared preflight/CLI edits and workspace mutations.

## Phase 2: Frozen Protocol, Fictional Records, and Prepared Runs

- Goal: Freeze reproducible intended populations and private truth before any NBIS work.
- Tasks:
  - [x] Implement pure eligibility/partition/capture selection in `protocol/partition.py`, using sorted inputs and versioned public-seed streams for scientific selection; validate group disjointness and selected-hash uniqueness.
  - [x] Implement fictional fields, export ordering, and opaque record/template IDs from private entropy independent of the public seed in `protocol/enrollment.py`; freeze ordering/bindings, private truth, and one intent row per A/B slot.
  - [x] Extend `artifacts.py` with typed run manifests, source-root mapping, immutable config/resource snapshots, guards, and no-replace run publication.
  - [x] Wire `prepare` to inventory and publish a fresh run with explicit exclusions/counts/prevalence. It must neither install NBIS nor extract templates.
- Testing Tasks:
  - [x] Use Hypothesis and explicit fixtures for default 4/6 group counts, 3/3 and 5/5 A/B sizes, known-probe prevalence, disjoint groups, distinct captures/hashes, deterministic ordering/seed behavior, custom smoke counts, and insufficient eligibility.
  - [x] Check unknown person metadata stays null; IDs/names do not encode source identity; truth/intent joins and all 16 intended slots exist before extraction.
  - [x] Inject snapshot/publication failures and destination collisions; verify no half-published run, setup-history mutation, source writes, or backend work. Reject unsupported modes and weakened safeguards before acquisition/mutation.
  - Commands: `uv run pytest tests/test_partition.py tests/test_prepare.py tests/test_artifacts.py tests/test_config.py tests/test_workspace.py -q`.
- Definition of Done: FR-002 / AC-005, AC-006, AC-007, AC-008 and FR-003 / AC-009, AC-010, AC-011 have deterministic, immutable preparation evidence; publication supports AC-022.
- Gate B: The frozen protocol and private intent/truth satisfy invariants independently of backend availability, and preparing the same scientific inputs reproduces assignments.
- Dependencies: Phase 1 inventory/models and safe publication/source resolution.
- Parallelizable Work: Pure partition property tests and fictional-record generation can proceed independently after model contracts stabilize; publish runs serially.

## Phase 3: Reusable NBIS Extraction and Validated Cache

- Goal: Extract real templates through a reusable adapter without changing Phase 2 feasibility behavior.
- Tasks:
  - [x] Add typed backend/template/extraction contracts in `backends/base.py` and `NbisBackend` fingerprint/extract methods in `backends/nbis.py`; no neural adapter or registry.
  - [x] Share the inspected lossless TIFF/raw → `cjpegl` → MINDTCT route and default XYT conventions with Phase 2 `verify`; retain existing entry points and evidence behavior.
  - [x] Fingerprint actual executable bytes/versions, preprocessing recipe, geometry/DPI, coordinates, and platform. Validate XYT row count, integer shape, coordinate/angle/quality bounds, and captured subprocess status.
  - [x] Add source/backend/recipe-keyed cache entries with integrity checks, per-key guards, unique staged publication, explicit failure records, and success-only reuse.
- Testing Tasks:
  - [x] Mock checked conversion/extraction calls, 120-second limits, malformed/empty/missing templates, changed source hashes, and process failures; never create fake successful templates outside synthetic boundary tests.
  - [x] Verify cache keys change with source/tools/recipe, corrupt outputs are rejected, failures are distinguishable and retryable only as new work, and interrupted/concurrent publication preserves valid entries.
  - [x] Preserve bootstrap/doctor and two-image feasibility regressions; attempt an early opt-in real single-capture extraction with retained FVC/NBIS resources, recording precise blockers if unavailable.
  - Commands: `uv run pytest tests/test_nbis_enrollment.py tests/test_nbis_resources.py tests/test_resource_io.py -q`; record the actual real-probe invocation in execution evidence.
- Definition of Done: Adapter/extraction/cache portions of FR-004 / AC-012, AC-013, AC-014, AC-015, FR-005 / AC-016, and FR-007 / AC-021 are implemented and verified at their boundaries; cohort orchestration/scoring remain subsequent gates.
- Gate C: Valid extraction and explicit failure/cache states pass synthetic checks; upstream calls are reused from inspected evidence, and genuine extraction has either evidence or an actionable blocker. A blocker cannot count as final real-integration acceptance.
- Dependencies: Phase 1 shared model/safety foundation; Phase 2 defines the frozen source/intent contract; existing verified NBIS resources.
- Parallelizable Work: Adapter fixtures and cache integrity tests are independent after contracts stabilize. Serialize cache/resource mutations and edits to shared NBIS helpers.

## Phase 4: Failure-Aware Enrollment and Test Export

- Goal: Enroll the frozen run and produce safe test-only artifacts while retaining original coverage.
- Tasks:
  - [x] Implement `extract_run`: validate prepared hashes, resolve/check NBIS through Phase 2, save operational overrides before mutation, pin actual backend identity, and attempt every intended slot with bounded workers and deterministic result ordering.
  - [x] Persist private attempt/results/failures/timings and separate calibration records/templates. A failed slot keeps its original group/side/truth membership; changed source content must not select a replacement.
  - [x] Build `attack/nbis` from allowlisted successful test records and copied opaque-named XYT files only. Exclude source metadata, conversions/side files, calibration population, paths to private data, and seeds.
  - [x] Publish completion/hash manifests last; include explicit incomplete counts and `calibration_status: uncalibrated`, `threshold: null`. Implement one published attempt per run and strict `--resume` readback.
  - [x] Separate extract from calibrate's current shared placeholder handler. Preserve omitted run settings, explicit false overrides, CPU restrictions, and nonzero incomplete-enrollment status regardless of `allow_partial`.
- Testing Tasks:
  - [x] Inject isolated and total extraction failures; verify remaining slots are attempted, all original denominators/truth remain fixed, failed slots are privately accounted for, and exported successful subsets are labeled correctly.
  - [x] Audit nested export schemas/files, contained references, opaque names, no links/hard-link shortcuts, no calibration records/source hashes/paths, and null decision threshold.
  - [x] Exercise worker-order independence, source/tool/intent tampering, offline missing assets, guard collisions, crash/disk failures, identical resume, stale resume rejection, and immutable completed outputs.
  - Commands: `uv run pytest tests/test_enrollment.py tests/test_attack_export.py tests/test_artifacts.py tests/test_phase3_cli.py tests/test_cli.py -q`.
- Definition of Done: Cohort integration completes FR-004 / AC-012, AC-013, AC-014, AC-015 and FR-006 / AC-018, AC-020; export inspection supports AC-019, and lifecycle checks cover AC-021, AC-022, AC-023.
- Gate D: All frozen slots have honest terminal outcomes or explicit interrupted status; no extraction result changes protocol membership; only allowlisted successful test templates leave the private boundary.
- Dependencies: Phases 1–3; the score-based isolation proof for AC-019 remains Gate E.
- Parallelizable Work: Export auditing fixtures can proceed alongside orchestration tests against stable contracts. Serialize run/cache/resource publication and shared CLI edits.

## Phase 5: Template-Only BOZORTH3 Scoring and Isolation

- Goal: Provide the genuine scorer Phase 4 can call with templates alone.
- Tasks:
  - [x] Implement `NbisBackend.score_matrix` over typed template references/opaque IDs, required compatibility fingerprints, validated hashes/XYT, and explicitly ordered probe/gallery lists.
  - [x] Stream deterministic row-major CSV plus result metadata using checked single-pair BOZORTH3 calls, bounded concurrency, and 120-second pair limits. Preserve observed zero scores; failures have blank/null scores and explicit incomplete status.
  - [x] Handle empty/singleton inputs and duplicate IDs; keep score metric/direction explicit. No threshold, predictions, source lookup, truth input, or batch optimization.
  - [x] Add a standalone isolation harness that scores a copied export with only NBIS tools and a separate output directory, with private/raw roots inaccessible and networking disabled.
- Testing Tasks:
  - [x] Test row/column mapping and pair ordering, input compatibility, empty shapes, valid zeros, bad/missing templates, invalid tool output, timeout, partial pair failure, and no invented negative-match scores.
  - [x] Prove the scorer cannot depend on run config/catalog/protocol or raw/truth paths; verify copied exports remain usable and uncalibrated.
  - [x] Opt in to a small genuine matrix and compare cells to independently checked single-pair BOZORTH3 calls; assert correctness/order without accuracy thresholds.
  - Commands: `uv run pytest tests/test_nbis_scoring.py tests/test_attack_export.py tests/test_nbis_resources.py -q`; capture actual isolated real-scoring invocation and environment in execution evidence.
- Definition of Done: FR-005 / AC-016, AC-017 and the isolation part of FR-006 / AC-019 are demonstrated; no enrollment-only artifact is presented as calibrated attack readiness.
- Gate E: Ordered scores and explicit failures work with only templates/tools; genuine cell parity and isolation evidence are required before final completion.
- Dependencies: Phase 3 backend contracts/tools and Phase 4 exported records/templates. Synthetic scorer tests may be authored earlier against the fixed contracts.
- Parallelizable Work: Numeric/status fixtures and isolation harness setup are independent; serialize actual output publication and shared backend edits.

## Phase 6: Real Integration, Compatibility, and Handoff

- Goal: Close all requirements with actual evidence and concise documentation.
- Tasks:
  - [x] Add opt-in Phase 3 integration using genuine FVC/NBIS, preserving the existing Phase 2 integration selection. Reuse/import managed resources without altering setup history; exercise online preparation when needed and offline reuse when prepared.
  - [x] Prepare default cohorts, attempt all 16 slots, record coverage/failures, and score a copied export. Require at least two successful gallery/probe templates with a genuine distinct-impression pair and an impostor pair; check order against single-pair calls.
  - [x] Run full compatibility checks: Phase 1/2 commands and locks, new CLI precedence/statuses, all unsupported NIST/DeepPrint production requests, and remaining exit-3 placeholders. Verify base use still needs neither neural packages nor a GPU.
  - [x] Update README/context/work-item docs with tested commands, artifacts, count/failure interpretation, strict resume/new-run policy, local/offline operation, CPU/platform provenance, and Phase 4 handoff.
  - [x] Run repository review, resolve findings, reconcile any documented design drift, and promote implementation statuses only with real proof paths. Audit all 8 FR / 26 nested ACs alongside installed harness gates.
- Testing Tasks:
  - [x] Run all required toolchain commands below, package/install smoke checks, and an ignore/export/provenance audit. Record coverage honestly without imposing a percentage target.
  - [x] Add `tests/test_phase3_integration.py` with the existing opt-in integration convention; document any additional Phase 3 selection variables when authored. Run its real enrollment and isolated scoring cases with cached assets and networking disabled where possible.
  - [x] Record actual platform, native versus emulated execution, binaries/versions, input/protocol/backend hashes, timings/bytes, real outcomes, and unresolved blockers. Never convert absent integration into a passed criterion.
  - Commands: `uv run pytest -m "not integration"`; after explicit opt-in and resource selection, `uv run pytest tests/test_phase3_integration.py -m integration -q`.
- Definition of Done: FR-008 / AC-024, AC-025, AC-026 and all earlier criteria have accurate proofs; all required checks/review pass. Genuine enrollment/scoring is required, without perfect-match, person-level, threshold, or accuracy claims.
- Gate F: Passing toolchain/review/harness checks plus real 16-slot attempted enrollment and isolated genuine scoring. If resource/platform blockers prevent the real gate, document them and leave AC-025 and implementation completion open.
- Dependencies: Gates A–E and genuine FVC/NBIS assets. Earlier Phase 2 feasibility alone does not satisfy this work item's integration gate.
- Parallelizable Work: Documentation and nested-proof audits can proceed against stable outputs; run final verification/review on one completed source state.

## Parallelization Notes

Execute gates in order; tests and local progress records accompany each phase. Pure partition tests, adapter fixtures, export audits, and scorer fixtures may be developed independently once their contracts are stable. This does not require multiple agents. Serialize shared config/CLI/artifact changes, dependency locks, and workspace/resource mutations. Keep source datasets read-only throughout.

## Phase Gate Summary

| Gate | Required outcome |
| --- | --- |
| A — Inventory | Deterministic canonical records and explicit rejections; safe operational inspection |
| B — Preparation | Frozen disjoint cohorts, fictional intent/private truth, immutable run publication |
| C — Extraction boundary | Verified NBIS route, typed template validation, integrity-checked cache and explicit failures |
| D — Enrollment | All intended slots retained; private calibration and allowlisted uncalibrated test export |
| E — Scoring | Ordered genuine BOZORTH3 scores using copied templates only, with explicit failure/empty states |
| F — Handoff | Real 16-slot attempt, isolated matrix parity, quality/review gates, and complete requirement evidence |

Required implementation toolchain from [tooling](../../../TOOLING.md):

```bash
uv sync --locked --group dev
uv run ruff check .
uv run ruff format --check .
uv run ty check
uv run pytest -m "not integration"
uv build
```

Use installed harness `validate_work_item.py --check all` before/after development and requirements FDD/plan/implementation gates at their lifecycle stages. Installed scripts live under `/Users/darren/.local/share/harness/skills/`, not this repository. The verifier ignores nested ACs: explicitly check all 26 IDs, statuses, references, and proof paths. For the implementation scan in this Git-less workspace, use the bounded temporary Git mirror documented in Phase 1/2 rather than allowing an unbounded root scan.

All six internal phases are complete; [execution](execution.md) records actual checks, review fixes, and platform limits. New-run identities/order use private entropy; scientific selection remains reproducible. Some planned tests share files rather than requiring one file per component.
