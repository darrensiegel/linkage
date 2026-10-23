# Phase 2 — Resource Acquisition and Backend Feasibility - Delivery Plan

Scope and reference artifacts:

- [PRD](prd.md), [FDD](fdd.md), and [canonical requirements](requirements.yml).
- These six implementation phases are internal to [roadmap Phase 2](../../phases.md).

## Scope

Deliver safe acquisition/import, provenance/cache management, operational bootstrap/doctor/fetch commands, and genuine backend feasibility evidence. Preserve Phase 1 setup history and external inputs. Defer canonical manifests, scientific protocols, production enrollment/matching, NIST parsing, and Colab conversion.

## Clarifications & Default Assumptions

- Use Python 3.11, uv, the existing package layout, and repository verification tools. Add only consumed dependencies; isolate neural packages and retain resolved locks.
- Upstream URLs/revisions/build flags/checkpoints/preprocessing are investigations, not assumed facts. Record discoveries and blockers before encoding adapter calls.
- Default bootstrap prepares/checks installation; `--verify-sample` explicitly checks real FVC extraction/scoring. Doctor is always read-only and local-only.
- Use the FDD operation snapshots/catalog, managed-input rules, statuses, source precedence, timeout limits, and exit/partial policy. No feature flags, hosted telemetry, or performance target applies.
- Require at least one genuine backend sample check for completion. Document unavailable backends precisely; never mark their unperformed integration checks verified. If neither works, the resource framework may progress, but final feasibility acceptance remains unmet.
- Track progress/evidence locally and run repository review. The installed harness misses nested AC records; explicitly audit all 24 canonical criteria alongside its commands.

## Phase 1: Upstream Investigation and Early Sample Probes

- Goal: Establish evidence-backed resource/build/loading routes before investing in adapters.
- Tasks:
  - [x] Inspect publisher resources, terms/notices, FVC archive layout/DPI, NBIS instructions/manuals, and DeepPrint extraction/model examples.
  - [x] Resolve real URLs/revisions/files/checksums where available; record environment requirements, image/coordinate conventions, preprocessing, scoring, and manual-import remedies in an investigation note/resource definition.
  - [x] Attempt a small real-sample probe for each available backend using project-local assets/environments. Preserve commands, hashes, outputs, platform/device, and precise blockers; retain reusable probe logic for later phases.
- Testing Tasks:
  - [x] Validate probe inputs and lossless conversions; check actual templates/vectors and matcher output without thresholds or accuracy claims.
  - [x] Distinguish successful retrieval/build from successful sample processing; confirm no restricted NIST access, substitute dataset, fabricated weights, or global installs.
  - Commands: Record the actual inspected upstream build/inference commands during execution; none are invented here.
- Definition of Done: Each resource/backend has an investigated route or an actionable blocker. Early evidence informs AC-008, AC-009, AC-012, AC-014, AC-015, AC-016, AC-017, AC-021, AC-022; this does not yet complete the automated resource commands.
- Gate: Encode upstream-specific behavior only after inspecting its source/instructions. An unavailable backend does not block work on the other or shared infrastructure.
- Dependencies: Existing Phase 1 shell and this work item's PRD/FDD.
- Parallelizable Work: NBIS and DeepPrint investigations are independent; publisher/data provenance notes can be prepared separately. Keep actual resource mutations sequential within a workspace.

## Phase 2: Resource Safety, Catalog, and Workspace Foundation

- Goal: Provide reusable acquisition/persistence boundaries before wiring backend installers.
- Tasks:
  - [x] Add typed resource requests/results, errors, and catalog records; extend config with FDD resource controls and explicit-source conflict validation.
  - [x] Implement streaming transfers, bounded retry/deadline policy, format/hash validation, safe extraction limits, redaction, staged publication, and catalog updates.
  - [x] Factor layout preparation from immutable setup-snapshot checks; add operation snapshots, mutation guard/recovery, managed-asset validation, and preservation of external inputs and prior valid resources.
- Testing Tasks:
  - [x] Cover timeouts/interruption/error pages, adversarial archive paths/links/special files, limits, checksum mismatch, stale cache, and offline direct/subprocess boundaries.
  - [x] Inject catalog/publication failures, guard collisions, and interrupted state; verify setup snapshots remain unchanged, forged managed paths are rejected, and unsafe/partial assets never become valid cache entries.
  - Commands: `uv run pytest tests/test_resource_io.py tests/test_resources.py -q`, plus lint/format/type checks and affected Phase 1 tests.
- Definition of Done: Shared behavior covers FR-001: AC-001, AC-002, AC-003 and FR-002: AC-004, AC-005, AC-006, AC-007; operational-history foundations support AC-020.
- Gate: Safety, offline, provenance, and workspace regressions pass with synthetic fixtures before resource adapters use these services.
- Dependencies: Phase 1 investigation establishes formats/limits and verified resource descriptors; the generic foundation need not wait for a blocked neural host.
- Parallelizable Work: Adversarial fixtures and redaction/catalog tests can be authored independently against the FDD. Serialize edits to config/workspace schemas and dependency locks.

## Phase 3: FVC Retrieval and Local Import

- Goal: Obtain and validate the public smoke dataset through the resource services.
- Tasks:
  - [x] Implement publisher DB1_B retrieval and read-only dataset-root/local-archive imports; preserve origin, notices, hashes, transport/DPI provenance, and validated cache registration.
  - [x] Validate expected finger/impression counts, filenames, grayscale image readability/dimensions, and documented metadata without producing the later canonical manifest.
  - [x] Wire `datasets fetch` to these services, with actionable failure/import instructions, source-conflict handling, and NIST rejection before any writes/network.
- Testing Tasks:
  - [x] Cover synthetic complete/incomplete/invalid archives, source overrides, offline import, original-file preservation, and cache reuse.
  - [x] Run opt-in publisher retrieval when available and actual local-archive import; record external outages rather than silently changing sources.
  - Commands: `uv run pytest tests/test_fvc_resources.py -q`; record the verified `fplink datasets fetch` online/local/offline invocations in execution evidence.
- Definition of Done: FR-003: AC-008, AC-009, AC-010, AC-011 are addressed with real publisher or explicit blocker evidence and tested local import; automatic retrieval is not claimed successful if unavailable.
- Gate: Valid FVC assets are reusable for sample checks, or a precise acquisition blocker remains. An actual sample source is required before the final feasibility gate.
- Dependencies: Phases 1–2; add/lock Pillow when image checks are introduced.
- Parallelizable Work: NBIS build preparation can proceed on the shared foundation; final sample verification waits for valid FVC inputs.

## Phase 4: NBIS Preparation and Feasibility

- Goal: Turn the investigated native route into repeatable project-local preparation and checks.
- Tasks:
  - [x] Implement official/local-source acquisition, prerequisite checks, copied-source patches, fingerprinted builds, saved logs, and read-only local-bin overrides.
  - [x] Implement benign executable checks and a small feasibility routine using the verified lossless image route and consistent `.xyt`/matcher conventions.
  - [x] Register installation/sample states and fingerprinted evidence; document any necessary container fallback with read-only dataset mounts and persistent output.
- Testing Tasks:
  - [x] Mock compiler/tool failures, timeouts, offline source import, changed recipes, and local overrides; verify no system package installation or source modification.
  - [x] Build/check actual NBIS when available, extract two distinct genuine FVC impressions, validate templates, and execute real BOZORTH3 scoring; preserve evidence and blockers.
  - Commands: `uv run pytest tests/test_nbis_resources.py -q`; record actual build/sample commands resolved in Phase 1 and opt-in NBIS integration results.
- Definition of Done: FR-004: AC-012, AC-013, AC-014 are covered; successful real checks contribute AC-021 and AC-022. Installation alone never establishes sample-verified status.
- Gate: Offline adapter tests pass and NBIS has a demonstrated route or precise blocker. A failed NBIS sample check does not prevent DeepPrint work.
- Dependencies: Phase 2 services and Phase 1 native investigation; Phase 3 assets for the real sample check.
- Parallelizable Work: Native preparation tests and neural environment work are independent once shared interfaces are stable.

## Phase 5: DeepPrint Assets, Worker, and Feasibility

- Goal: Prepare the inspected pretrained release without coupling neural dependencies to the CLI/NBIS.
- Tasks:
  - [x] Implement pinned upstream source/model acquisition, complete-content validation, local overrides, notices/provenance, and manual import for unavailable public hosting.
  - [x] Establish a locked isolated worker environment using verified upstream Python/dependency requirements; exchange JSON jobs and non-pickle outputs through controlled paths.
  - [x] Implement the limited feasibility routine with verified loading/preprocessing/scoring, inference mode, vector checks, and explicit device/platform outcomes.
- Testing Tasks:
  - [x] Mock quota/login responses, missing/wrong checkpoints, worker errors/timeouts, invalid vectors, and offline dependency/model-hub attempts; confirm CLI/NBIS remain usable without neural packages.
  - [x] Check genuine templates/scoring from two FVC impressions when assets/environment permit; capture actual shape, dtype, normalization, device, commands, and blockers without substituting weights or training.
  - Commands: `uv run pytest tests/test_deepprint_resources.py -q`; record opt-in worker/sample commands only after upstream verification.
- Definition of Done: FR-005: AC-015, AC-016, AC-017 are implemented/tested where available; real checks contribute AC-021 and AC-022. Unavailable integration evidence stays explicitly unverified with remedies.
- Gate: Mocked boundary tests pass; real DeepPrint feasibility or a specific reproducible blocker is recorded. No missing neural asset disables NBIS.
- Dependencies: Phase 1 neural investigation, Phase 2 services, and Phase 3 FVC inputs for real checks; implementation may proceed despite an NBIS blocker.
- Parallelizable Work: Worker fixtures/documentation can proceed independently of native backend changes; avoid concurrent catalog/lock mutations.

## Phase 6: Command Integration, Verification, and Handoff

- Goal: Deliver the coherent public workflow and close requirements with actual evidence.
- Tasks:
  - [x] Wire bootstrap/doctor and sample controls to shared resolution/orchestration; report all requested backend outcomes, requested-depth success, partial policy, actionable remedies, and preserved placeholders.
  - [x] Verify doctor performs no writes/fetch/install, including in a missing workspace, and acquisition records operational config without changing Phase 1 setup history.
  - [x] Update concise README/context/work-item docs with tested online/import/offline commands, catalog/evidence locations, platform limits, blockers, and handoff inputs for roadmap Phases 3/6.
  - [x] Complete repository review, resolve findings, record requirement proofs/status accurately, and run final harness/nested-AC audits.
- Testing Tasks:
  - [x] Exercise CLI/Python results, all-backend failure isolation, explicit-false precedence, source conflicts, allowed/disallowed partial exits, stale evidence, and no-success cases.
  - [x] Run real acquisition/bootstrap/sample/doctor workflows for available backends, then repeat with offline/cache/local imports. Require at least one genuine backend check; verify every other available backend too.
  - [x] Run the full toolchain below, package/install smoke checks, ignore/redaction audit, and documentation walkthrough; record native versus emulated environments precisely.
  - Commands: `uv run pytest tests/test_resource_cli.py -q`, all offline tests, and opt-in integration selections documented by implementation.
- Definition of Done: FR-006: AC-018, AC-019, AC-020 and FR-007: AC-021, AC-022, AC-023, AC-024 have evidence; all other criteria are audited against actual results. Conditional upstream blockers remain explicit, never converted into successful checks.
- Gate: Required checks/review pass, at least one backend processes genuine FVC templates and scores them, and every requested backend has an honest final state. If neither backend works, final feasibility acceptance remains open.
- Dependencies: Phases 2–5 implemented with real checks or documented upstream blockers; Phase 1 investigation/evidence reconciled with final adapters.
- Parallelizable Work: Documentation and evidence audits can proceed against stable commands. Final verification/review uses a single completed source state.

## Parallelization Notes

The sequence prioritizes early uncertainty reduction and a working FVC/NBIS route. Independent investigations, fixtures, and backend modules may overlap after their dependencies pass; this does not require multiple agents. Serialize workspace mutations, schemas, CLI registration, and lock changes. Keep safety tests and concise progress records with each phase rather than deferring them to handoff.

## Phase Gate Summary

| Gate | Required outcome |
| --- | --- |
| A — Investigation | Inspected facts or precise blockers for every resource/backend; early sample attempts recorded |
| B — Foundation | Safe transfer/extraction, offline policy, catalog/history, and workspace tests pass |
| C — FVC | Validated import/retrieval and reuse; publisher failures explicit |
| D — NBIS | Repeatable native preparation/checks and real feasibility or documented blocker |
| E — DeepPrint | Isolated verified loading path and real feasibility or documented blocker |
| F — Handoff | Coherent commands, passing quality/review gates, accurate AC evidence, at least one genuine backend sample check |

Required implementation checks from [tooling](../../../TOOLING.md):

```bash
uv sync --locked --group dev
uv run ruff check .
uv run ruff format --check .
uv run ty check
uv run pytest -m "not integration"
uv build
```

External integration remains opt-in and separate from ordinary offline tests. Run installed harness requirements/FDD/plan/implementation validation at the appropriate lifecycle stages, supplemented by nested AC/proof checks. Use the Phase 1 bounded-mirror approach if the installed implementation verifier cannot find a Git root in this workspace.

All six implementation phases are complete. Evidence and tested platform limits are recorded in [execution](execution.md); feasibility results do not establish scientific accuracy.
