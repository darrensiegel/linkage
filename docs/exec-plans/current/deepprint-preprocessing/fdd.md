# DeepPrint Preprocessing Investigation - Functional Design Document

## 1. Executive Summary

Add explicit, opt-in DeepPrint research recipes while leaving the Phase 6 grayscale worker and environment unchanged. Sequentially diagnose existing vectors, integrate the actual pinned binarizer, compare a tiny development-only geometry/weight set, then calibrate and evaluate once on unused people.

## 2. Requirements & Assumptions

FR-001 / AC-001 AC-002: preserve hashes and freeze populations. FR-002 / AC-003 AC-004: branch diagnostics and checkpoint/batch verification. FR-003 / AC-005 AC-006 AC-007: full upstream transform, explicit recipes and safe cache/package identities. FR-004 / AC-008 AC-009: predeclared development selection, independent size-matched calibration/final. FR-005 / AC-010: shared interfaces, ordinary gates, isolated linkage and review. NIST SD4 ridge width4 and FVC2004 width1.8 are named derived candidates, not dataset-specific SD302/FVC2002 validation claims.

## 3. Repository Context Summary

Existing schema3 neural packages and DeepPrintScorer assume equal branch sum. DeepPrintBackend fingerprints the legacy worker/lock/environment and runs extract_slots. Upstream binarization imports cv2 through visualization utilities; original locked environment lacks it. Current generic main allocation can freeze 120 unused people into two 60-person populations with identical union ratios (20/3/37).

## 4. Proposed Design

### 4.1 Component Roles & Interactions

New deepprint preprocessing helper remains worker-only; research worker invokes pinned upstream LazilyAllocatedBinarizer. Config DeepPrintRecipe is optional, so absent settings preserve legacy behavior. Provider fingerprint binds preprocessing helper, research worker/lock/environment, consulted upstream files and recipe; excludes texture_weight, which is score policy rather than extraction. New headless OpenCV environment is prepared separately, never installed into baseline environment. Branch diagnostics consume templates and private labels after extraction, never leak truth to linker.

### 4.2 State & Data Flow

Snapshot baseline → metadata reserve unused calibration/final → branch diagnostics/checkpoint tests → full-frame Gabor parity/preview → development geometry comparisons → small weight grid → seal chosen config → fresh calibration → seal decision → final extraction/link/evaluation once → wheel isolation/private evaluation.

### 4.3 Lifecycle & Ownership

Research outputs are fresh immutable runs outside tracked source. Baseline worker/lock and old assets are preserved. Study declaration and selection receipt are immutable private artifacts with content hashes. Development uses the historical40 people; new120 selected from remaining people split60/60. No final scoring before chosen config and calibration decision are sealed.

### 4.4 Alternatives Considered

Do not replace Gabor with CLAHE, train a localization network or tune test thresholds. Explicit recipe settings avoid new dataset branches. Separate environment/worker avoids invalidating baseline scientific identities. Geometry rules depend on each image alone.

## 5. Interfaces

Add optional AppConfig.deepprint with preprocessing grayscale|upstream-gabor, positive ridge_width, foreground_margin null|nonnegative, texture_weight null|[0,1]. Caller chooses settings identically for any dataset. Add diagnostics command/service accepting finalized template package + matching private run/analysis and a fresh output. New worker accepts recipe, optional private preview output and returns per-input foreground fraction/preprocessing geometry alongside vectors. Weighted scorer/package schema4 carries texture_weight; null remains exact historical sum. Research setup uses a separate hash-locked environment and validates its distribution inventory. Public APIs/CLI remain dataset agnostic.

## 6. Data Model & Storage

Keep template vector format512 float32 and branch norms. New weighted neural score/export/package models carry explicit alpha without modifying schema3 readers. Package content/decision and analysis requests bind weight. Grayscale schema3 packages remain readable. Private diagnostics store branch genuine/impostor scores, mate margins, opaque hub counts and aggregate rank1. Recipe controls/worker/helper/source/environment hashes form extraction identity. Public aggregate study report omits IDs/images/paths. Study declaration records disjoint people privately; selection records development-only ranking metric and deterministic ties.

## 7. Consistency & Transactions

Use existing bundles/seals. Scientific state sequence is strict: declaration before development experiments, selection before fresh calibration, decision before final test export. A wrapper-only lower-level study may explicitly enroll calibration slots separately, then enroll test slots after sealing decision without changing identities. One final scored condition is allowed. Failed input/status retains original denominators. Reusing templates for score-only alpha diagnostics is explicit and never changes prior artifacts.

## 8. Caching Strategy

Preprocessing/geometry/source/environment changes invalidate extraction keys. Alpha changes reuse valid templates but new score/package/analysis identities; never silently reuse a threshold from another alpha. New environment cache validates lock and inventory. Historical artifacts remain hashes unchanged.

## 9. Performance & Scalability Posture

CPU batches and exact blocked comparisons remain bounded. Predeclared geometry: full, foreground bbox with10% margin, foreground bbox with25% margin. Foreground uses grayscale image-only Gaussian-smoothed intensity threshold220 (8-bit), with padding clamped to image. All-white/invalid masks fail visibly. Gabor always follows crop/pad/resize. Weight grid0,.25,.5,.75,1 is inexpensive and reuses vectors. No large sweep or speed claim.

## 10. Failure Modes & Resilience

Missingcv2/changedupstream/invalidlock blocks new recipe without modifying baseline. Validate strict checkpoint loading including all BatchNorm buffers; order/batch differences beyond tolerance block study. Poor or collapsed foreground previews are recorded and candidate excluded with reason, never swapped based on final outcomes. Insufficient fresh people aborts final allocation. Reject-all and undefined denominators remain explicit.

## 11. Observability

Record recipe/weight, tensor hashes, foreground coverage, model/runtime/platform, branch score quantiles, rank1, true-mate-minus-best-impostor margins and gallery top1 counts. Add Wilson95% unknown FPIR interval and exact one-sided95% upper bound for zero accepted unknowns, with person-independent sampling caveat. Calibration and final each have gallery23; each57probes includes37unknowns.

## 12. Security & Privacy

All biometric previews and per-record diagnostics stay in ignored/private output. No source modifications, uploads, secrets or new restricted downloads. Headless OpenCV stays isolated. Upstream source is pinned and hashed including preprocessing helper dependency files. Linker accepts templates/scoring metadata only. No test-controlled cropping or mate-based alignment.

## 13. Testing Strategy

TDD synthetic vector diagnostics/weights, image-only geometry, schema3 compatibility, schema4 binding, recipe/cache invalidation and safe diagnostics publication. Genuine complete upstream loader preprocessing parity, vector parity, BatchNorm strict loading and batch/order invariance. Privately view small previews and record actual ridge coverage. Reuse original40 only for development selection. Calibrate/evaluate on fresh120 with equal gallery23, explicit counts and uncertainty. Test wheel-only linkage on final package, then private evaluation. Run lint/format/type/offline/build, review and harness gates.

## 14. Backwards Compatibility

AppConfig.deepprint absent selects unchanged legacy worker/recipe/environment. Omit optional null from legacy scientific fingerprints. Retain schema3 models and dispatcher; schema4 adds alpha. Original baseline files/results remain immutable; append an erratum rather than rewriting original measured numbers.

## 15. Risks & Mitigations

A source-derived recipe may still fail on SD302: compare measured ranking and report honestly. Development selection can overfit40people: fresh calibration/final and small predeclared set. Finite unused population prevents 1% guarantees:37unknowns improve support but remain limited. No new neural model or population claim.

## 16. Open Questions & Follow-ups

No blocking questions. Default study choices are predeclared here; exact selected candidate follows development data. Rotated multitemplate, learned localization, larger external cohorts and margins remain future work.

## 17. References

[PRD](prd.md), [requirements](requirements.yml), [Phase6 evidence](../phase6/execution.md), [specification](../../../../linkage.md), [architecture](../../../../ARCHITECTURE.md), [testing](../../../TESTING.md), [security](../../../SECURITY.md).


## Implemented Study Lifecycle Detail

Weighted decisions use schema2 (`gallery-max-weighted-v1`); legacy schema1 decisions retain their serialization. New schema4 template packages bind alpha explicitly. `study-calibrate` checks declaration/recipe/selection, population counts and reserved manifest hash before calibration-only extraction. `study-final` claims both declaration-wide and per-run exclusive guards, extracts the remaining final slots, requires identical calibration replay and performs final linkage/evaluation. Output destinations must be fresh. Singleton evaluation duplicates and discards one input; odd crop geometry receives at most one white parity pixel before upstream padding. See execution.md for the actual conservative reject-all result and limitations.
