# DeepPrint Preprocessing Investigation - Product Requirements Document

## 1. Overview

Investigate and correct the omitted pinned-upstream ridge binarization in a separate, sequential research work item. Preserve Phase 6 grayscale baselines. Deliver explicit dataset-agnostic recipe/score controls, branch diagnostics, upstream parity and fresh person-disjoint validation.

## 2. Background & Problem Statement

Pinned upstream evaluation applies FVC2004 binarization(1.8) and NIST SD4 binarization(4.0) after loader resize; our worker omitted them. Existing parity reproduced our prior wrapper, not the full upstream pipeline. SD4 parameters are only a declared SD302 candidate. Original NIST rank-1 was 3/17; original test people are now development-only.

## 3. Goals & Non-Goals

### Goals

Complete-path parity; branch diagnosis; controlled binarization and foreground geometry candidates; frozen development-selected recipe/weight; larger calibration with evaluation-sized gallery; one untouched final evaluation.

### Non-Goals

Training, new models/localization weights, multi-template rotations, threshold margins, arbitrary large parameter sweeps, restricted downloads, changing historical results or Phase 7/8 roadmap scope.

## 4. Users & Use Cases

Researcher configures recipes, runs private branch diagnostics and audits genuine development/calibration/final evidence. Reviewer independently links frozen finalized templates without images/model/truth.

## 5. UX / UI Requirements

Existing run/stage APIs remain shared across datasets. Add explicit deepprint recipe settings and a private diagnostics command; config rather than dataset-name branches selects ridge width/geometry/weight. Examples use caller-supplied paths; raw/processed fingerprint previews remain private.

## 6. Functional Requirements

Requirements are found in requirements.yml

## 7. Acceptance Criteria (Testable)

Requirements are found in requirements.yml

## 8. Non-Functional Requirements

Preserve sources, artifacts, baseline worker/environment and templates. Neural dependencies stay isolated and hash-locked. Scientific selection is metadata-only; use fresh run/cache identities for recipe changes, no test tuning or fabricated evidence.

## 9. Data, Interfaces & Dependencies

Reuse canonical captures and immutable protocol stages. A separate production worker imports the pinned upstream binarizer itself. Snapshot all consulted upstream preprocessing source; use an explicit headless OpenCV dependency for its visualization import. Numeric templates retain normalized branches and non-pickle storage. Weighted score metadata must travel in finalized packages.

## 10. Repository & Platform Considerations

Follow ARCHITECTURE, STACK, TOOLING, TESTING, SECURITY, CODEREVIEW and OPERATIONS contracts. Linux x86-64 CPU/emulation is the tested route. Keep all source-specific parsing in adapters; no hardcoded data roots.

## 11. Feature Flagging, Rollout & Migration

No feature flags present in this work item

## 12. Telemetry & Success Metrics

Local counts, rank-1, genuine/impostor distributions, true-mate minus highest-impostor margin, gallery top-match concentration, coverage, visual foreground fractions and timings. Report calibration unknown support and final uncertainty; improvement is measured, not assumed.

## 13. Risks & Mitigations

Preprocessing mismatch: verify actual upstream tensor and vector parity. Leakage: freeze unused people before development scoring, seal chosen recipe/weight before calibration and final. Unknown SD302 ridge scale: label SD4-derived settings and use a tiny predeclared geometry set. Preserve baseline and report negative results.

## 14. Open Questions & Assumptions

### Open Questions

No blocking product questions; exact recipe is selected on development data only.

### Assumptions

Use historical 40 NIST people for development. Reserve 120 previously unused people for calibration/final (60/60), leaving others unused if available. Each split has 20 overlap, 3 A-only, 37 B-only: gallery23 and probes57. Abort rather than reuse people if insufficient. Final 60 people remain unscored until recipe/weight and calibration policy are sealed.

## 15. QA Plan

Offline numeric/geometry/cache/schema/diagnostic tests plus all regressions. Genuine checkpoint/BatchNorm strict loading and batch/order checks; exact processed tensor upstream parity; visual private previews; controlled development candidates; size-matched calibration/final with distinct people; installed-wheel template-only linkage; review and required tooling/harness gates.

## 16. Definition of Done

- [x] Canonical requirements and architecture/plan validated.
- [x] Sequential implementation and tests complete.
- [x] Genuine evidence, review and final proofs recorded.
