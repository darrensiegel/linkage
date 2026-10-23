# Phase 6 — DeepPrint Integration and Backend Comparison - Product Requirements Document

## 1. Overview

Integrate the genuinely verified pretrained DeepPrint encoder into the existing research CLI and compare it with NBIS on the same frozen protocols. Both FVC and approved local NIST inputs must use the same dataset-agnostic services; switching datasets or backends requires arguments/configuration only. Phase 6 is implemented and validated; execution.md records genuine results and limitations. Completed Phase 5 remains the baseline.

## 2. Background & Problem Statement

The [roadmap](../../phases.md) assigns production neural integration and backend comparison to Phase 6. [linkage.md](../../../../linkage.md), sections 5–11 and 13, supplies the scientific and privacy contracts. Phases 3–5 implement complete NBIS experiments on both datasets. [Phase 2 evidence](../phase2/execution.md) establishes genuine isolated Linux x86-64 CPU inference, not production enrollment or scientific accuracy.

At intake, `backends/deepprint.py` managed resources/feasibility and `workers/deepprint_worker.py` assumed exactly two images. Enrollment, calibration, attack models, standalone linkage and orchestration still bound NBIS types or paths. Production now uses a separate batch worker and registry-owned dispatch. Configuration accepting DeepPrint is therefore insufficient evidence of production support. Extend these shared boundaries while retaining established NBIS behavior.

## 3. Goals & Non-Goals

### Goals

- Promote verified assets and preprocessing to bounded production inference with validated templates and provenance.
- Run either backend or both through shared frozen selection, calibration, template-only linkage, private evaluation and reporting.
- Compare quality, original-cohort coverage and measured performance without silently changing populations.
- Preserve FVC/NIST interchangeability, person separation, source preservation and independent attack execution.

### Non-Goals

- Training, reconstruction, encoder replacement, ANN search, multi-finger fusion or test-driven selection.
- New datasets/categories, restricted-data acquisition, hardcoded data locations or a separate neural dataset pipeline.
- Mandatory accelerator support, native macOS certification, Colab delivery or general interrupted-stage recovery; the latter handoff work remains Phases 7–8.
- Guaranteed accuracy, a prescribed speed advantage or population guarantees from small empirical samples.

## 4. Users & Use Cases

- Researcher: change backend/configuration arguments to execute NBIS, DeepPrint or both on one frozen protocol using either supported dataset.
- Reviewer: reproduce backend-specific thresholds, inspect coverage and compare paired outcomes without access to identifying source metadata.
- Independent analyst: link a finalized DeepPrint attack package using templates and compatible scoring software only, without images, truth, checkpoint or encoder inference.

## 5. UX / UI Requirements

Extend existing commands and Python services, including `run`, `extract`, `calibrate`, `link`, `evaluate` and `report`. Preserve CLI-over-YAML precedence, resolved configuration and returned versioned artifact paths. `--backend all` requests both backends on a single frozen protocol rather than preparing different cohorts. Staged execution must support adding the second backend without overwriting the first or regenerating private identities.

Document equivalent FVC/NIST configurations using caller-supplied paths and a single configuration argument change. Show backend/device/batch settings, progress, genuine failure status and comparison output locations. Incomplete scientific coverage remains visible and nonzero; resource setup's partial-success control must not turn an incomplete experiment into success.

## 6. Functional Requirements
Requirements are found in requirements.yml

## 7. Acceptance Criteria (Testable)
Requirements are found in requirements.yml

## 8. Non-Functional Requirements

Keep neural imports and pinned inference dependencies in the isolated worker; ordinary CLI use and NBIS require no torch installation. Use bounded batches and blocked exact scoring, with separate controls from NBIS workers where needed. Preserve offline execution once assets are prepared, checked subprocess timeouts, immutable publication, strict compatible readback and success-only cache reuse. Record measured throughput rather than imposing an ungrounded target.

Treat templates as biometric assets. Preserve sources and accepted NIST terms, including acknowledgment and deletion obligations. Keep images, templates, source identifiers and private outcomes out of version control/public reports; opaque attack packages are not automatically publishable. No hosted telemetry or service is needed.

## 9. Data, Interfaces & Dependencies

Reuse canonical capture records, adapter-owned eligibility/preparation, schema-1 FVC and schema-2 main protocols, private intended enrollment slots and aggregate context. All source-format interpretation stays in adapters. Backend-specific preprocessing and templates belong in backend/worker boundaries, not dataset branches in orchestration, evaluation or reporting.

The verified worker emits float32 512-dimensional vectors: two upstream L2-normalized 256-dimensional branches, concatenated without renormalization, combined norm approximately square root of two. Preserve its raw dot-product convention, higher is more similar; do not silently substitute unit-vector cosine. Store numeric data without pickle, with shape/dtype/finite/nonzero checks and scoring compatibility metadata.

Reuse pinned source/checkpoint, restricted loading, worker lock/environment evidence and resource safety checks. A production fingerprint must bind source/checkpoint, preprocessing, worker/environment and score convention. No new upstream availability or platform claim is made by this PRD. The FDD must define backend-discriminated artifact schemas, compatibility readers and a stable comparison interface before implementation.

## 10. Repository & Platform Considerations

Follow [architecture](../../../../ARCHITECTURE.md), [stack](../../../STACK.md), [tooling](../../../TOOLING.md), [testing](../../../TESTING.md), [security](../../../SECURITY.md), [operations](../../../OPERATIONS.md), [review](../../../CODEREVIEW.md) and [issue tracking](../../../ISSUE_TRACKING.md). Use Python 3.11 orchestration, existing Typer/Pydantic services and repository-local tracking.

Linux x86-64 CPU is the required initial neural route; emulation must be identified. GPU/MPS, ARM neural and native macOS remain unsupported/unverified unless separately tested and recorded. Adding a backend must preserve completed NBIS artifacts and legacy readback, not require migrating old runs.

## 11. Feature Flagging, Rollout & Migration

No feature flags present in this work item

## 12. Telemetry & Success Metrics

Local evidence reports intended/scorable populations, extraction and scoring failures, known-probe correct/wrong acceptance and rejection, unknown FPIR, rank-1, accepted precision and actual denominators. Include separate backend thresholds, calibration support/resolution and reject-all status. Compare original-cohort results and explicitly identified common-successful records; never conflate conditional accuracy with coverage.

Measure extraction, model startup/loading, matching-only and total attack times, throughput, actual template sizes, hardware, threads, device and batch size. Separate resource setup and cache hits from fresh computation; synchronize any supported accelerator timings. Present accuracy and achieved errors before speed. Tiny FVC and limited NIST unknown counts cannot establish a population 1% FPIR guarantee.

## 13. Risks & Mitigations

- Existing NBIS assumptions: audit shared stage types, paths, receipts, loaders and validators; retain legacy regressions.
- Changed neural geometry or scoring: preserve inspected upstream preprocessing and score convention; verify against genuine inference before interpreting accuracy.
- Biased comparison: freeze intended membership once, retain backend failures and report paired support explicitly without test-driven threshold refitting.
- Large models and datasets: reuse one loaded model per job, bounded batches, success-only caches and blocked scoring.
- Leakage or dependency contamination: keep neural runtime isolated and demonstrate installed-package linkage with no raw/private assets or encoder.
- Missing resources or unsupported devices: report blocked/partial status honestly; keep available NBIS evidence usable without claiming both-backend completion.

## 14. Open Questions & Assumptions

### Open Questions

No blocking product questions remain. The FDD and implementation define backend dispatch, schema evolution, worker job/result contracts, comparison artifacts and configurable memory controls. The genuine NIST validation cohort is selected and frozen from metadata before either backend's test scoring; its size is not a product default.

### Assumptions

- Phase 5 is complete; do not reopen its 11 requirements / 31 verified criteria or treat its historical genuine results as new Phase 6 results.
- Approved NIST data and verified assets may be reused locally through explicit parameters; their paths and availability are not application defaults.
- Initial production input retains current supported 500 DPI single-finger captures. Document upstream geometry and any justified adaptation for NIST without inventing segmentation, resampling or validation claims.
- Shared protocols include the same intended slots, opaque records, scientific seed and private truth for both backends. Backend thresholds remain separately calibrated on calibration people only.
- General recovery, universal relocation and comprehensive handoff hardening remain Phase 7; Phase 6 must still invalidate incompatible artifacts/cache entries and preserve completed results.

## 15. QA Plan

Offline tests use synthetic images, metadata and numeric vectors, never fabricated research results or committed biometrics. Exercise both datasets through identical services, both backend dispatch paths, numeric/worker validation, batching/order, failed slots, cache invalidation, attack allowlists, calibration isolation, ties/reject-all and exact scoring parity. Hand-count comparison denominators when backend failures differ. Retain existing NBIS and schema/readback regressions; ordinary tests need no network or pretrained assets.

Opt-in genuine integration must execute both backends end-to-end on a frozen FVC protocol and a predeclared manageable approved NIST cohort. Record commands, resources, actual devices/hardware, counts, timings, exclusions and limitations. Verify unchanged sources and matching outputs from a copied installed-wheel DeepPrint package in a network-disabled environment with no raw images, private truth, checkpoint or encoder source mounted. Evaluate those predictions privately afterward. Run repository implementation gates and scientific/privacy review before claiming delivery; no experiments were rerun for this analysis.

## 16. Definition of Done

- [x] Phase 6 product scope, baseline, assumptions and verification expectations captured.
- [x] Canonical requirements captured and structurally validated.
- [x] PRD validation passes.
- [x] FDD and ordered implementation plan trace all acceptance criteria.
- [x] Production implementation, required checks, review and genuine dual-dataset/backend evidence complete; execution.md retains weak neural outcomes and platform limitations.
