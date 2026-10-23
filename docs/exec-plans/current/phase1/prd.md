# Phase 1 — Development Environment and Application Shell - Product Requirements Document

## 1. Overview

Provide a reproducible development environment and an installable `fplink` application shell so the researcher can develop the experiment in small, verified steps. Scope follows [Phase 1](../../phases.md) and sections 3–4 of [linkage.md](../../../../linkage.md).

## 2. Background & Problem Statement

At intake, the repository contained specifications and harness guidance, with no application or executable checks. Later phases need a consistent package, configuration boundary, workspace, and CLI before integrating external biometric resources.

## 3. Goals & Non-Goals

### Goals

- Establish the agreed Python toolchain and a working CLI/configuration foundation.
- Make local setup, validation, and extension straightforward and repeatable.
- Keep application logic reusable for the eventual Google Colab notebook.

### Non-Goals

- Downloading datasets/models, building NBIS, or implementing backend inference.
- Dataset inventory, scientific protocols, matching, calibration, metrics, or reports.
- Colab conversion, containers, GPU validation, or full experiment resume semantics.

## 4. Users & Use Cases

- Researcher/developer: install the project, inspect commands, validate configuration, and prepare a local workspace without biometric assets.
- Future contributor: run automated checks and extend application services independently of the CLI.

## 5. UX / UI Requirements

Use Typer with discoverable help and package version output. Invalid input must name the offending setting and give an actionable error. Unimplemented stages must explicitly identify their status and exit unsuccessfully; no simulated results or backend-readiness claims.

## 6. Functional Requirements

Requirements are found in requirements.yml

## 7. Acceptance Criteria (Testable)

Requirements are found in requirements.yml

## 8. Non-Functional Requirements

Use project-local environments and workspace files, without sudo, global pip installs, or source-dataset modification. Application help, configuration, and offline tests require no network or neural runtime. Initial dependency installation may require network access. Preserve existing workspace contents and fail clearly on filesystem errors. No latency target is established for this shell.

## 9. Data, Interfaces & Dependencies

Use Python 3.11, Typer, Pydantic, and PyYAML for the shell. Use uv, `uv_build`, Ruff, ty, pytest, pytest-cov, and Hypothesis as established in repository docs. NumPy, Pillow, scikit-learn, pandas, and Matplotlib remain the planned scientific stack; add them when consumed rather than creating unused imports. DeepPrint dependencies remain optional and deferred.

Configuration covers dataset/backend selection, paths, seed, protocol/calibration settings, and runtime controls from the specification. Provide FVC smoke and local-NIST examples. Data/model validation and hardware execution belong to later phases.

## 10. Repository & Platform Considerations

Follow [architecture](../../../../ARCHITECTURE.md), [stack](../../../STACK.md), [tooling](../../../TOOLING.md), and [testing](../../../TESTING.md). Use `src/fplink/`, `tests/`, `configs/`, `pyproject.toml`, and a committed `uv.lock`. Keep CLI parsing separate from callable configuration/workspace services for Phase 8.

Linux x86-64 is the initial target. Record the actual host used for shell checks; distinguish shell portability from untested NBIS, neural, CUDA, and MPS support. Work-item tracking stays local; review follows `docs/CODEREVIEW.md`.

## 11. Feature Flagging, Rollout & Migration

No feature flags present in this work item

## 12. Telemetry & Success Metrics

Hosted telemetry is disabled. Success is demonstrated by reproducible locked setup, an installed console command, correctly resolved configuration, safe workspace creation, and passing development gates. No experiment-performance claims are made.

## 13. Risks & Mitigations

- Shell scope expands into the experiment: defer external resources and scientific stages explicitly.
- CLI defaults overwrite YAML choices: distinguish omitted options from explicit values, including false booleans.
- Future worker dependency conflicts: keep heavyweight neural packages outside the base environment.
- Notebook conversion duplicates logic: keep reusable services independent of Typer.

## 14. Open Questions & Assumptions

### Open Questions

- None blocking this PRD; FDD will define the concrete shell validation/workspace interaction and error conventions.

### Assumptions

- Retain the specified Python 3.11 baseline; select compatible current tool releases during implementation.
- All specification command names appear in help now; scientific actions remain explicit nonzero placeholders.
- Phase 1 persists resolved configuration only for an explicit setup/validation action; it does not create a completed experiment run.
- The Phase 8 Colab direction supersedes earlier CLI-only wording for the final deliverable; Phase 1 remains CLI-first.

## 15. QA Plan

Automate CLI help/version and placeholder behavior, defaults/YAML/CLI precedence, invalid configuration, safe YAML handling, workspace idempotence, and write-failure handling using temporary directories. Verify explicit false values and missing NIST input. Use synthetic fixtures only; register external integration tests as opt-in.

Run repository lint, formatting, type, offline unit-test, and package-build gates. Verify the built wheel installs and exposes `fplink` in a clean local environment. Manually follow the README setup/configuration walkthrough and record tested platforms and limitations. Property-based scientific tests follow in later phases.

## 16. Definition of Done

- [x] PRD sections complete, scope and assumptions explicit.
- [x] Canonical requirements captured and structure validated.
- [x] PRD validation passes.
- [x] Implementation acceptance criteria, development gates, documentation updates, and repository review completed; see execution.md. Scientific backend execution remains outside this phase.
