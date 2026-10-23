# Implementation Phases

High-level roadmap derived from [linkage.md](../../linkage.md). Each phase gets its own PRD, FDD, development plan, and implementation through the full harness lifecycle. Detailed tasks and internal implementation phases belong in those work items.

The CLI supports rapid initial development and iteration. The final deliverable is a Google Colab notebook for running the full experiment and sharing its results, extending the original specification's CLI-first scope.

## Phase 1 — Development Environment and Application Shell

Establish Python tooling, package structure, the `fplink` CLI shell, configuration, and the local workspace. Provide a working foundation for development and automated checks.

## Phase 2 — Resource Acquisition and Backend Feasibility

Establish reproducible retrieval, local import, and provenance for public FVC data, NBIS source, and DeepPrint code/model assets. Verify one real sample through each available backend early; record blockers without preventing progress on the other backend. NIST data remains user-supplied.

## Phase 3 — Dataset Preparation and Enrollment

Build the FVC inventory and canonical manifest, freeze reproducible calibration/test cohorts, and construct fictional databases with separate private truth. Integrate real NBIS template extraction and matching while preserving the template-only attack boundary.

## Phase 4 — First Complete Linkage Experiment

Complete calibration, standalone template-only linkage, evaluation, and basic reporting. Deliver a real NBIS/FVC end-to-end run with honest failure accounting and explicit smoke-test limitations.

## Phase 5 — NIST Dataset Support

Add local SD302 inventory, documented capture parsing, explicit selection, and manifest overrides. Apply the established experiment pipeline with person-level separation; validate with fixtures and real approved data when available.

## Phase 6 — DeepPrint Integration and Backend Comparison

Integrate the verified pretrained encoder in an isolated worker environment. Run the same frozen protocols through both backends and compare accuracy, coverage, and performance on clearly identified cohorts.

## Phase 7 — Reproducibility and Research Handoff

Finish offline/resume behavior, cache invalidation, platform guidance, and report completeness. Deliver repeatable commands, recorded resource versions, tested backend/platform status, and documented limitations.

## Phase 8 — Convert to Python Notebook

Convert the developed experiment into a Google Colab notebook that runs the full workflow and presents shareable results. Reuse the validated implementation, adapt setup and data access to Colab, and preserve reproducibility, scientific safeguards, and restrictions on sharing biometric artifacts.

Phases build in order. Resource verification starts early; unavailable DeepPrint assets or NIST data must not block the NBIS/FVC demonstration. Scientific safeguards and tests apply throughout, including the Colab conversion.
