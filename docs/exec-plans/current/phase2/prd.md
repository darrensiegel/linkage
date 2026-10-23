# Phase 2 — Resource Acquisition and Backend Feasibility - Product Requirements Document

## 1. Overview

Make public resources reproducibly obtainable and backend feasibility visible before building the experiment. Follow [Phase 2](../../phases.md) and [linkage.md](../../../../linkage.md), sections 2–5: acquire/import FVC DB1_B, prepare NBIS and DeepPrint assets, and verify a real sample through each available backend.

## 2. Background & Problem Statement

At planning time, Phase 1 supplied the package, configuration, and workspace shell; resource commands were placeholders and upstream routes were unverified. Phase 2 now resolves those gaps; see execution.md. Discovering those incompatibilities now prevents later experimental work from depending on invented or unusable assets.

## 3. Goals & Non-Goals

### Goals

- Acquire or locally import validated resources, preserve provenance, and reuse valid caches offline.
- Make bootstrap and readiness checks operational with independent backend outcomes.
- Demonstrate genuine sample extraction/scoring for available backends and document precise blockers for unavailable ones.

### Non-Goals

- Canonical manifests, cohort partitioning, fictional databases, calibration, linkage, or scientific reports.
- Production enrollment/matching adapters and full neural pipeline integration, owned by Phases 3 and 6.
- SD302 acquisition or parsing, model training, reconstruction, benchmarks, or Colab conversion.

## 4. Users & Use Cases

- Researcher: fetch the public smoke dataset, bootstrap backends, and inspect whether required assets actually work.
- Offline/local-asset user: import archives, binaries, source, and checkpoints without modifying originals or contacting remote services.
- Future implementer: consume recorded revisions, preprocessing decisions, and real-sample evidence rather than rediscover upstream assumptions.

## 5. UX / UI Requirements

Retain `fplink bootstrap`, `doctor`, and `datasets fetch` with actionable errors, paths, and per-backend status. Explain downloaded/imported, reused, verified, and blocked states distinctly. `doctor` inspects without fetching or installing. Missing resources must identify a supported remedy. Stage commands beyond acquisition/readiness remain explicit placeholders; dataset inventory belongs to Phase 3.

## 6. Functional Requirements

Requirements are found in requirements.yml

## 7. Acceptance Criteria (Testable)

Requirements are found in requirements.yml

## 8. Non-Functional Requirements

Use project-local storage, environments, checked subprocesses, timeouts, bounded retries, and safe extraction. Never install system packages, alter source datasets, bypass access controls, or fabricate results. Preserve license notices and existing valid artifacts. Resource failures must remain scoped; no latency/throughput target applies. No secrets or signed access URLs belong in saved provenance or messages.

## 9. Data, Interfaces & Dependencies

Extend existing Typer/Pydantic/PyYAML services on Python 3.11, with uv and the established verification tools. Add only consumed dependencies such as Pillow/NumPy and a verified public-model downloader; keep neural packages in an optional, isolated environment if required upstream. Keep services callable outside the CLI for eventual Colab use.

Use the specification's publisher links as investigation starting points, not verified downloads or APIs. Resolve actual versions, URLs, build instructions, model files, and preprocessing during implementation. Persist resource identity, source, hashes, retrieval/import information, notices, revisions, build/environment details, and verification status in `resources.lock.json`, with local build/feasibility evidence. No experiment run is created.

## 10. Repository & Platform Considerations

Reuse [architecture](../../../../ARCHITECTURE.md), [stack](../../../STACK.md), [tooling](../../../TOOLING.md), [testing](../../../TESTING.md), and [operations](../../../OPERATIONS.md). Resources stay beneath the existing workspace; external override inputs remain read-only. Phase 1 currently rejects inputs within the workspace and preserves one immutable setup snapshot: adapt those boundaries so validated managed assets are reusable without weakening external-input safety or silently rewriting setup history.

Target Linux x86-64 first; distinguish native hardware from Docker emulation. Record tested platform/device combinations. NBIS must work without a GPU. Native macOS/Apple Silicon, CUDA, and MPS remain unsupported or unverified until actually tested. A documented NBIS container fallback may be used if needed.

## 11. Feature Flagging, Rollout & Migration

No feature flags present in this work item

## 12. Telemetry & Success Metrics

No hosted telemetry. Local evidence measures resources acquired/reused, cache validation, build/check outcomes, and actual sample feasibility. Success requires usable resource-management commands and at least one backend verified on a real public FVC sample; the other may remain explicitly blocked. Acquisition or import alone never establishes backend readiness or experimental validity.

## 13. Risks & Mitigations

- Publisher outages, quotas, or gates: clear failure, bounded attempts, and tested local-import paths without changing datasets.
- Legacy NBIS or neural dependency incompatibilities: inspect upstream instructions, isolate environments, record reproducible patches, and preserve independent backend operation.
- Unsafe or corrupt assets: validate archives/content/hashes, reject unsafe paths and error pages, and load only trusted selected checkpoints.
- Early sample checks mistaken for experiment results: label them feasibility evidence; do not select thresholds or claim matching accuracy.

## 14. Open Questions & Assumptions

### Open Questions

- Resolved during implementation: see [investigation](investigation.md) for verified publisher routes, pins, build commands, and worker dependencies.
- CPU inference and upstream FVC preprocessing passed on Linux x86-64; distribution/platform limits are recorded in the investigation.

### Assumptions

- Public asset retrieval is authorized within the workspace; gated terms and restricted SD302 access are not.
- All-backend acquisition attempts both backends; an unavailable optional backend does not prevent a verified one from being used.
- A lightweight feasibility harness may call verified upstream code directly. Full reusable extraction/matching integration remains in later phases.
- If neither backend can process a genuine sample, record the blocker and leave the real-backend acceptance criterion unmet.

## 15. QA Plan

Automate download failures/timeouts/retries, safe extraction, corrupt/error-page rejection, hash/cache checks, interruption recovery, offline behavior, local overrides, provenance redaction, per-backend failure isolation, and Phase 1 compatibility using synthetic fixtures and mocked external boundaries. Verify unsafe assets never become valid cache entries.

Use opt-in integration checks for actual FVC retrieval/import and backend feasibility. Record exact commands, platform, versions, and sample outputs; ordinary tests need no network or biometric assets. Run the repository lint, format, type, unit-test, build, and review gates. Confirm NIST fetch never contacts a remote host and `doctor` never installs or repairs resources.

## 16. Definition of Done

- [x] PRD sections, scope, assumptions, and upstream questions documented.
- [x] Canonical requirements captured and structure validated.
- [x] PRD validation passes.
- [x] Resource commands, provenance, local/offline recovery, both genuine backend sample checks, review, and verification gates complete; see [execution](execution.md).
