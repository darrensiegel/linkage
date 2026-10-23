# Phase 3 — Dataset Preparation and Enrollment - Product Requirements Document

## 1. Overview

Turn acquired FVC2002 DB1_B captures into a reproducible, private enrollment run and NBIS template artifacts. Follow [roadmap Phase 3](../../phases.md) and [linkage.md](../../../../linkage.md), sections 3–4, 6–8, and 11–13. The requested `current/phases.md` is absent; `docs/exec-plans/phases.md` is the existing roadmap.

## 2. Background & Problem Statement

Phase 1 supplies typed configuration and workspace setup. Phase 2 supplies safe acquisition/import, resource fingerprints, read-only doctor, and genuine two-image backend feasibility. At planning time, `datasets/fvc.py` validated resource structure but produced no canonical capture records; `backends/nbis.py` only verifies two fixed impressions. Inventory, protocols, enrollment, and reusable scoring were absent; `datasets inspect`, `prepare`, and `extract` were placeholders. Phase 3 now implements these services; see execution.md.

Phase 3 must freeze intended cohorts before extraction, enroll distinct captures, and prevent source identities or images from entering attack artifacts. Phase 2 evidence must not be mistaken for a complete experiment.

## 3. Goals & Non-Goals

### Goals

- Inventory FVC captures with canonical metadata, hashes, provenance, and explicit rejection reasons.
- Freeze deterministic finger-disjoint calibration/test cohorts and A/B assignments.
- Construct fictional records, private truth, and genuine NBIS enrollment with reusable template-only scoring.
- Hand off safe, explicitly uncalibrated artifacts for Phase 4.

### Non-Goals

- Threshold selection, standalone linkage decisions, evaluation metrics, scientific reports, or a complete `run` workflow (Phase 4).
- NIST parsing/custom NIST manifests (Phase 5), DeepPrint production enrollment/comparison (Phase 6), or Colab (Phase 8).
- General orchestration, complete cross-stage resume (Phase 7), training, reconstruction, or performance benchmarking.

## 4. Users & Use Cases

- Researcher: inspect local/acquired FVC data, prepare a seeded run, and enroll real NBIS templates without changing source data.
- Phase 4 implementer: consume frozen cohorts, failure-aware enrollment, private truth, and a scorer accepting only templates.
- Future Colab user: call the same services directly from Python.

## 5. UX / UI Requirements

Make `datasets inspect`, `prepare`, and `extract --run-dir ... --backend nbis` operational. Show counts as fingers/captures, selected versus rejected inputs, run/artifact locations, and enrollment completeness. Preserve YAML/CLI precedence and actionable exit statuses. Inspection does not enroll or create a protocol. Preparation does not extract; extraction consumes the frozen run. Unsupported datasets/backends/modes must fail clearly rather than silently substitute. `run`, `calibrate`, `link`, `evaluate`, and `report` remain explicit placeholders.

## 6. Functional Requirements

Requirements are found in requirements.yml

## 7. Acceptance Criteria (Testable)

Requirements are found in requirements.yml

## 8. Non-Functional Requirements

Source data and external tools remain read-only. Use bounded image handling, checked timed subprocesses, safe paths, and atomic/versioned publication. No secrets or source metadata belong in attack artifacts. Preserve completed results and original enrollment denominators on failure. Record timings and template sizes without a throughput target. Templates remain biometric artifacts; their absence of images does not make them safe to publish.

## 9. Data, Interfaces & Dependencies

Canonical capture fields follow linkage.md: `sample_id`, `dataset_id`, `subject_id`, `finger_position`, `finger_id`, `subject_group_id`, `impression_id`, `device_id`, `encounter_id`, `capture_type`, `relative_path`, `source_sha256`, `width`, `height`, `dpi`, `metadata_provenance`. Unknown person/position/encounter metadata stays null; do not invent device/session claims. DB1_B uses dataset-qualified finger groups and documented 500 DPI.

Persist local `inventory.csv`, `rejected_samples.csv`, `protocol.json`, run-resolved config/resource provenance, `private/truth.jsonl`, `private/enrollment_manifest.jsonl`, failure/timing records, and separated calibration/test templates. Test attack records/templates contain opaque IDs and fictional fields only. Phase 4 will add calibrated decision configuration before linkage; Phase 3 artifacts explicitly lack a usable threshold.

Reuse `AppConfig`, resource catalog/import services, hashing/atomic/subprocess helpers, and the verified lossless NBIS/default-coordinate route. Extend NBIS to the specification's fingerprint/extract/score-matrix boundary; keep neural dependencies isolated. Exact layouts and service signatures belong in the FDD.

## 10. Repository & Platform Considerations

Use Python 3.11, uv/uv_build, Pydantic, Typer, Pillow, Ruff, ty, pytest, pytest-cov, and Hypothesis; add only consumed dependencies through uv. Keep services independent of CLI presentation. Read [stack](../../../STACK.md), [tooling](../../../TOOLING.md), [testing](../../../TESTING.md), [security](../../../SECURITY.md), and [operations](../../../OPERATIONS.md).

Preserve Phase 1 setup snapshots, Phase 2 catalogs/history, and existing command behavior. Reuse validated managed resources without triggering workspace-init input-overlap rejection. Save run configuration separately from workspace setup. Linux CPU is the verified NBIS route; record native/emulated environments honestly. No new platform/GPU claim is required. Review follows docs/CODEREVIEW.md; work stays in this local item, with no external tracker.

## 11. Feature Flagging, Rollout & Migration

No feature flags present in this work item

## 12. Telemetry & Success Metrics

No hosted telemetry. Local success signals are reproducible cohort assignments, complete inventory/rejections, opaque artifact separation, genuine NBIS enrollment/scoring, explicit failures, and passing verification gates. FVC smoke counts cannot support low-error or person-level claims. No threshold or accuracy target applies in this phase.

## 13. Risks & Mitigations

- Tiny data or invalid captures: report eligibility/exclusions; fail insufficient default cohorts rather than reuse identities.
- Enrollment failures: keep intended memberships/truth fixed and record missing templates explicitly.
- Metadata leakage: export only allowlisted records and `.xyt` templates; test a copied artifact directory with raw data/private truth inaccessible.
- Changed inputs/tools or interrupted writes: verify stage fingerprints and preserve prior outputs; never reuse stale templates as valid.
- Scope creep: distinguish successful enrollment from calibrated, attack-ready, or scientifically evaluated results.

## 14. Open Questions & Assumptions

### Open Questions

No product decision blocks the FDD. Resolve artifact versioning, scorer output layout, and any NBIS batch invocation against current source/manuals during architecture/design; preserve checked single-pair scoring as the correctness baseline.

### Assumptions

- Default FVC smoke mode uses 4 calibration fingers (2 overlap/1 A-only/1 B-only) and 6 test fingers (4/1/1). Existing explicit smoke-count overrides may select a smaller valid cohort; `main` mode is deferred.
- Capture choice is seeded and deterministic over sorted canonical IDs, uses distinct impressions/hashes, and makes no cross-device/session claim. Record IDs, fictional names, and export ordering use private per-run entropy so the public seed cannot reveal links; frozen bindings support readback.
- Calibration enrollment remains separate from test attack records. Test packages are enrollment-only until Phase 4 supplies a calibrated threshold; no placeholder threshold is invented.
- Real FVC/NBIS integration is available from Phase 2. Synthetic offline tests remain mandatory; genuine integration remains opt-in and must pass for implementation completion.

## 15. QA Plan

Automate canonical parsing/null metadata, malformed/duplicate inputs, group/hash disjointness, exact smoke counts, deterministic selection, insufficient cohorts, fictional/opaque records, frozen failure accounting, cache invalidation, and safe publication. Use Hypothesis for partition invariants and synthetic fixtures with distinct hashes. Preserve existing tests and run repository lint/format/type/test/build gates plus review during implementation.

Run opt-in real FVC preparation/enrollment and a small NBIS score matrix; verify matrix ordering against checked single-pair calls. In isolation, score copied templates with no images/truth available and audit all exported metadata. Record versions, sample/cohort hashes, coverage, commands, and platform; make no accuracy claim. PRD validation verifies documentation only.

## 16. Definition of Done

- [x] PRD scope, phase boundaries, assumptions, and verification expectations documented.
- [x] Canonical requirements captured and structurally validated.
- [x] PRD validation passes.
- [x] Implementation, genuine 16-slot enrollment/scoring, isolation, review, and requirement proofs complete; see [execution](execution.md).
