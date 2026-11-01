# DeepPrint Preprocessing Investigation - Delivery Plan

[PRD](prd.md) and [FDD](fdd.md) define scope.

## Scope

Execute six phases sequentially; preserve old baseline and final holdout. No training, new model, rotations or margin policy.

## Clarifications & Default Assumptions

Use caller-supplied data/assets/workroots. Research worker is CPU-only and isolated. SD4-derived Gabor4 is a candidate; absent recipe remains historical grayscale. Final unknown support37 cannot prove1% population FPIR.

## Phase 1: Preserve Baselines and Declare Populations

**Goal:** Baseline hashes and disjoint development/calibration/final declaration exist.

**Tasks:**

- [x] Hash baseline artifacts and pinned worker/environment; reserve metadata-only fresh120 people before scoring. Record omission erratum; inspect all upstream preprocessing dependencies.

**Testing Tasks:**

- [x] Focused offline tests and actual phase evidence for AC-001 AC-002; record commands/results in execution.md.

**Definition of Done:** Baseline hashes and disjoint development/calibration/final declaration exist.

**Gate:** AC-001 AC-002 have scoped evidence before next phase.

**Dependencies:** Validated intake/design.

**Parallelizable Work:** Sequential by user request; only independent read-only checks may overlap.

## Phase 2: Branch Diagnostics and Inference Invariants

**Goal:** Diagnostics have hand-counted tests and real invariance evidence.

**Tasks:**

- [x] Implement private branch diagnostics with synthetic tests, run on historical embeddings, verify strict checkpoint/BatchNorm and batch/order invariance.

**Testing Tasks:**

- [x] Focused offline tests and actual phase evidence for AC-003 AC-004; record commands/results in execution.md.

**Definition of Done:** Diagnostics have hand-counted tests and real invariance evidence.

**Gate:** AC-003 AC-004 have scoped evidence before next phase.

**Dependencies:** Phase1 gate.

**Parallelizable Work:** Sequential by user request; only independent read-only checks may overlap.

## Phase 3: Complete Upstream Preprocessing and Recipe Integration

**Goal:** Offline regression and genuine full-upstream parity pass.

**Tasks:**

- [x] Add isolated research worker/environment, explicit recipe config, safe foreground geometry, weight-aware packages/scoring and cache/readback fingerprints. Prove full-frame processed tensor/vector parity and inspect private previews.

**Testing Tasks:**

- [x] Focused offline tests and actual phase evidence for AC-005 AC-006 AC-007; record commands/results in execution.md.

**Definition of Done:** Offline regression and genuine full-upstream parity pass.

**Gate:** AC-005 AC-006 AC-007 have scoped evidence before next phase.

**Dependencies:** Phase2 gate.

**Parallelizable Work:** Sequential by user request; only independent read-only checks may overlap.

## Phase 4: Sequential Development Experiments and Frozen Selection

**Goal:** Predeclared candidates/weight grid complete; immutable selection receipt exists.

**Tasks:**

- [x] Run Gabor4/fullframe first, then margin.10/.25 on historical development people. Select by known-probe rank1 then normalized mate margin then fixed candidate order. Examine alpha grid and seal winner before new calibration.

**Testing Tasks:**

- [x] Focused offline tests and actual phase evidence for AC-008; record commands/results in execution.md.

**Definition of Done:** Predeclared candidates/weight grid complete; immutable selection receipt exists.

**Gate:** AC-008 have scoped evidence before next phase.

**Dependencies:** Phase3 gate.

**Parallelizable Work:** Sequential by user request; only independent read-only checks may overlap.

## Phase 5: Fresh Size-Matched Calibration and Final Evaluation

**Goal:** Fresh populations disjoint, final outputs bound to sealed policy, isolation parity recorded.

**Tasks:**

- [x] Use fresh120 people split60/60 with20overlap3Aonly37Bonly, gallery23 in each. Calibrate selected recipe/weight on calibration only; seal decision before final scoring. Run final once, record uncertainty and independent wheel linkage/private evaluation.

**Testing Tasks:**

- [x] Focused offline tests and actual phase evidence for AC-009; record commands/results in execution.md.

**Definition of Done:** Fresh populations disjoint, final outputs bound to sealed policy, isolation parity recorded.

**Gate:** AC-009 have scoped evidence before next phase.

**Dependencies:** Phase4 gate.

**Parallelizable Work:** Sequential by user request; only independent read-only checks may overlap.

## Phase 6: Review, Documentation and Verification Closure

**Goal:** All criteria supported by actual code/test/genuine proofs.

**Tasks:**

- [x] Run all required tooling/build gates, delegated scientific/privacy review, fix findings, update docs/requirements and verify baseline hashes unchanged.

**Testing Tasks:**

- [x] Focused offline tests and actual phase evidence for AC-010; record commands/results in execution.md.

**Definition of Done:** All criteria supported by actual code/test/genuine proofs.

**Gate:** AC-010 have scoped evidence before next phase.

**Dependencies:** Phase5 gate.

**Parallelizable Work:** Sequential by user request; only independent read-only checks may overlap.

## Parallelization Notes

Implementation/experiments are sequential. Review delegation follows harness-review requirements; it does not run competing experiments.

## Phase Gate Summary

Gates A–F correspond to baseline freeze, diagnostics/invariants, upstream parity, development selection, untouched final and closure. Final scientific failures remain visible; no favorable result is required.
