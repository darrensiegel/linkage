# Phase 5 — NIST Dataset Support - Delivery Plan

Scope and reference artifacts:

- [PRD](prd.md)
- [FDD](fdd.md)
- [Canonical requirements](requirements.yml)
- [Roadmap Phase 5](../../phases.md)

## Scope

Deliver approved local SD302 b/d support through the existing NBIS experiment while preserving FVC. Both datasets MUST use the same commands, orchestration, and shared processing. Switching requires arguments/configuration only. Confine parsing, eligibility, defaults, source validation, and dataset descriptions to adapters; shared stages consume canonical records, capabilities, explicit protocol settings, and frozen context.

Include safe explicit archive preparation, recursive inventory, documented parsing, CSV selection, person-grouped main allocation, compatible protocol readback, aggregate reporting, and genuine opt-in evidence. Preserve original data and completed artifacts, calibration/test isolation, failure denominators, and template-only linkage. No restricted downloads, guessed metadata/results, resampling, invented segmentation, DeepPrint production integration, website, training, or Colab work.

All seven phases are complete; [execution.md](execution.md) records the actual checks, genuine outcomes and remaining limitations. Checked tasks refer to that evidence, not documentation validation alone.

## Clarifications & Default Assumptions

- Roadmap source is `docs/exec-plans/phases.md`; the earlier `current/phases.md` reference does not exist.
- Approved archives exist outside the repository. Every root, archive, manifest, errata file, tool path, and output is caller supplied; never embed the acquisition location or tokens in code/examples.
- The adapter reads extracted images. Explicit `datasets unpack-local` prepares b/d into separate fresh destinations. The expanded b archive exceeds the current 4 GiB safety budget; raise limits only per explicit operation, retaining existing defaults elsewhere.
- Initial enrollment uses publisher-provided 8-bit grayscale 500 DPI single-finger images. Keep 1000 DPI variants in representation evidence, but never count them as independent impressions or silently resample them.
- Default NIST selection is one right-index finger/person, 30/70 calibration/test, and 60/20/20 overlap/A-only/B-only within each split union. Hamilton allocation and deterministic ties follow the FDD; empty required groups fail.
- FVC smoke counts and legacy artifact bytes remain compatible. Person/finger units and dataset limitations are adapter metadata, not dataset-name branches in shared code.
- Known R segmented-thumb ambiguity is conservatively excluded unless resolved by documented local evidence. Do not infer identity corrections from matching results.
- Linux CPU/container is the established NBIS path. Record actual platform/emulation; native macOS and new GPU support remain unverified.
- Real NIST validation is preselected: right index, rolled, 500 DPI, A=U/B=V, seed 733, first 40 eligible people in a purpose-separated metadata-only shuffle. Produce a local explicit-pair manifest before extraction. This gives 12 calibration and 28 test people, with allocation 7/3/2 and 17/6/5, and 64 intended enrollment slots. These are planned counts, not observed results.
- Genuine integration failures remain explicit. Fewer than 40 eligible people blocks this validation protocol; document an amended protocol before scoring rather than quietly selecting a more favorable cohort. Poor accuracy alone is not a failing scientific result.
- No blocking product questions remain. Unexpected source layouts, relevant new errata, or invalid checksum/image evidence are upstream blockers to record, not facts to invent.

## Phase 1: Canonical Dataset Boundary and FVC Compatibility

**Goal:** Establish the shared contracts before adding NIST behavior.

**Tasks:**

- [x] Define typed `PreparedDataset`, canonical eligible group/pair input, split-unit/capability metadata, aggregate report context, and source-snapshot contract in the dataset boundary. Keep private provenance separate from aggregate projections.
- [x] Resolve FVC/NIST adapters through one preparation-boundary mapping. Keep dataset-name lookup out of downstream stages. Preserve `AppConfig` service entry points and CLI-over-YAML precedence.
- [x] Wrap existing FVC inventory, pairing/defaults, and source verification in the adapter contract. Keep FVC smoke selection/readback behavior stable; avoid an unrelated rewrite.
- [x] Define shared dispatch by protocol mode and schema version, and adapter-owned validation hooks. Inventory/inspection must not require installed NBIS.
- [x] Add a short work-item execution record identifying baseline commands, current platform, compatibility risks, and the module changes planned for shared orchestration/reporting.

**Testing Tasks:**

- [x] Add adapter contract tests using canonical synthetic captures; demonstrate that shared consumers need neither source filename parsing nor dataset-name checks.
- [x] Establish FVC protocol/readback/export regression evidence before changing schema loaders. Preserve private/public RNG separation.
- [x] Run focused existing configuration, inventory, partition, and artifact tests plus the new contract tests under the locked Python environment. Use `uv run pytest -m "not integration" <affected test files>` with actual test paths recorded in the execution record.

**Definition of Done:** Canonical contracts and FVC adapter are exercised through the existing public APIs; current FVC artifacts still load and scientific selection is unchanged.

**Gate A:** Review the shared boundary for AC-016, AC-028, AC-029, AC-030, AC-031. Reject a parallel NIST orchestrator or downstream dataset-name branching before proceeding.

**Dependencies:** None beyond the approved PRD/FDD and existing Phase 4 baseline.

**Parallelizable Work:** Fixture design and import safety research are independent after canonical field ownership is agreed. Keep contract and shared-module edits serial; this plan does not require parallel agents.

## Phase 2: Portable Local Preparation and SD302 Inventory

**Goal:** Convert approved local archives into validated canonical inventory without altering originals.

**Tasks:**

- [x] Implement `datasets unpack-local` and a local import service using safe extraction, fresh staging/destination, archive/tree receipt, optional expected SHA-256, and explicit positive `max-expanded-bytes`. Extend the generic extractor with a keyword budget while preserving the 4 GiB default and all traversal/link/member-count checks.
- [x] Add optional `dataset.errata` / `--errata` input with path validation and CLI precedence. Persist effective roots, including manifest-parent fallback, and apply input/workspace separation checks consistently.
- [x] Implement the b/d parser against the FDD path/token table. Create synthetic documented-pattern fixtures before applying production parsing to real extracted imagery.
- [x] Validate contained paths, namespace identities, dimensions, image decoding, isotropic DPI, acquisition identity, and supported bit depth. Distinguish supplied segments from slap composites; avoid decoding unsupported trees.
- [x] Validate both inspected checksum dialects (`sha256,filename` and `checksum,filename`), preserve notices/version/errata evidence, and expose mismatch/malformed-sidecar failures. Apply the documented conservative R-thumb exclusion.
- [x] Write deterministic inventories/rejections and canonical adapter context: known people, physical fingers, captures, devices/types/DPI, duplicate representations/hashes, and reasons. Treat auxiliary metadata as metadata rather than failed captures.
- [x] Return clear missing-root, ZIP-only-root, unsupported-input, and missing-checksum/errata diagnostics. NIST preparation must never fetch FVC or restricted data.

**Testing Tasks:**

- [x] Exercise extraction traversal, links, duplicate destinations, partial failure cleanup, expected-hash mismatch, and explicit expansion budgets using bounded fixtures/mocked stream metadata rather than multi-GiB allocations. Verify source bytes stay unchanged.
- [x] Cover every documented parser shape, invalid/conflicting fields, grayscale/DPI handling, checksum dialects, errata, rejected categories, and alternative DPI encodings of the same acquisition.
- [x] Test arbitrary relocated roots, wrapped/separate b/d trees, CLI root alias conflicts, workspace overlap, and effective-root persistence. Block sockets and verify inspection needs no backend.
- [x] Run focused offline tests for dataset input/configuration, NIST inventory, local import, and generic resource regressions.

**Definition of Done:** Synthetic input yields accurate canonical inventory/rejections with traceable metadata and safe portable import; no code depends on the acquisition directory.

**Gate B:** AC-001 through AC-009 and AC-024 have focused input/inventory coverage. Unsafe input cannot publish a valid-looking preparation or silently substitute a dataset.

**Dependencies:** Gate A for adapter contracts. Input safety must pass before real archive unpacking in Phase 7.

**Parallelizable Work:** Parser fixtures and local extraction fixtures are independent once shared interfaces are fixed; reconcile CLI/configuration changes serially.

## Phase 3: Manifest Overrides and Canonical Pair Preparation

**Goal:** Produce explicit eligible physical-finger pairs without leaking source-specific logic into allocation.

**Tasks:**

- [x] Implement strict canonical CSV columns plus optional `pair_id`/`side`, JSON provenance, row-level diagnostics, contained path resolution, and manifest-only/root-plus-allowlist scope semantics.
- [x] Reconcile declared metadata/hashes/dimensions with local evidence. Require evidence-backed corrections for ambiguous/renamed captures and known errata; unsupported categories and unsafe references remain forbidden.
- [x] Implement adapter-owned finger/capture/device filters, independent-acquisition and hash checks, duplicate representation handling, deterministic device-pair coverage selection, and per-person canonical pairs.
- [x] Enforce exact explicit pairs or fail without replacement; distinguish selection from later membership allocation. Require a valid pair for every eligible person even if ultimately assigned to one side only.
- [x] Freeze manifest-byte/canonical-row fingerprints and adapter eligibility/exclusion context. Capture known people/group IDs separately from physical fingers.

**Testing Tasks:**

- [x] Test malformed/duplicate headers and rows, missing files, stale assertions, orphan sides, multiple pairs/finger, mixed explicit/unpaired candidates, cross-person/finger pairs, and corrected versus forbidden overrides.
- [x] Test requested/global device rules, deterministic unconstrained ties, side-specific restrictions, one physical acquisition represented twice, repeated hashes, and unavailable selected positions.
- [x] Verify manifest relocation and root-plus-manifest selection behavior, and that manifest changes invalidate preparation identity. Use synthetic multi-finger people without real NIST records.
- [x] Run focused offline manifest, adapter selection, input-safety, and FVC compatibility tests.

**Definition of Done:** Both adapters can supply the shared canonical group/pair contract; CSV selection is reproducible, validated, and cannot bypass scientific or path constraints.

**Gate C:** AC-010, AC-011, AC-012, AC-013, AC-029 are covered before generic main allocation consumes the pairs.

**Dependencies:** Gates A–B.

**Parallelizable Work:** Document CSV examples with synthetic data while implementing validation; do not change pair semantics independently in allocation code.

## Phase 4: Generic Main Allocation and Versioned Frozen Protocols

**Goal:** Allocate canonical groups with correct person separation while preserving FVC smoke and legacy readback.

**Tasks:**

- [x] Implement dataset-agnostic main allocation over prepared groups/pairs in `protocol/selection.py`; use explicit mode/capabilities rather than dataset-name branches.
- [x] Implement seeded purpose-separated selection and Hamilton rounding with documented tie ordering. Report realized union counts, side counts, mate prevalence, and exclusions; reject empty groups and insufficient populations before enrollment.
- [x] Generate opaque records/templates/names and independently shuffled sides using private entropy, preserving existing separation from the public scientific seed.
- [x] Add schema-2 `group-main-v1` protocol support with strict group/side/finger/hash/acquisition/count validation, while leaving schema-1 FVC serialization and semantics unchanged.
- [x] Update protocol loading and stage consumers through one schema dispatch; avoid new defaults that modify legacy document hashes. Persist canonical context and source-selection identity with frozen intent.

**Testing Tasks:**

- [x] Verify the planned 40-person allocation independently: calibration 7/3/2, test 17/6/5, 64 slots, and correct prevalence. Test rounding ties, changed fractions/seeds, tiny populations, and empty-group rejection.
- [x] Test multi-finger person grouping, same-finger overlap, acquisition/hash uniqueness, one-sided membership, private randomness, and equivalent selection after root relocation.
- [x] Test malformed protocol counts/slots, schema dispatch and existing FVC artifact readback without rewriting old files.
- [x] Run focused partition/protocol/readback tests and the shared adapter contract suite.

**Definition of Done:** One allocation boundary supports configured smoke/main behavior with reproducible scientific intent, correct split units, and compatible readers.

**Gate D:** AC-014, AC-015, AC-016 and allocation portions of AC-030/AC-031 pass. Freeze must precede extraction; no score or extraction outcome can influence membership.

**Dependencies:** Gate C and stable Phase 1 contracts.

**Parallelizable Work:** Reporting-context fixtures can be drafted against the frozen schema. Serialize protocol and reader changes so all consumers agree on validation rules.

## Phase 5: Shared Pipeline, Source Integrity, and Aggregate Reporting

**Goal:** Run both adapters through the existing experiment without dataset coupling or loss of scientific accounting.

**Tasks:**

- [x] Integrate generic preparation/selection into `prepare_run`, enrollment, stage loaders, and `run_experiment`. Replace FVC-only guards with adapter validation and backend capability checks; retain NBIS-only production restrictions.
- [x] Keep NBIS preprocessing/source geometry rules, success-only cache, and source checks dataset agnostic. Use only known-compatible 500 DPI inputs; no new conversion recipe or zero-template fallback.
- [x] Route source snapshot validation through adapter hooks; bind parser/sidecar/errata/manifest/settings fingerprints and revalidate before source-dependent completed-run reuse. Preserve fresh-run relocation equivalence without silently relocating existing runs.
- [x] Retain existing calibration/search policy, separate finalized exports, immutable stages, strict compatible readback, and partial/nonzero outcome semantics. Do not add interrupted-stage repair.
- [x] Replace hardcoded FVC provenance, metrics limitations, report text/plot labels, and summary logic with frozen canonical context. Use legacy schema normalization for older evaluations.
- [x] Preserve private truth and original known/unknown denominators through failures; audit allowlisted test packages, aggregate reports, hidden files, and stage context for source identifiers/paths.
- [x] Record local counts, exclusions, empirical resolution, coverage, timings, and hardware without telemetry or new performance targets. Keep image decoding/matching bounded and offline inputs network-free.

**Testing Tasks:**

- [x] Parameterize stage-service tests over both adapter fixtures. Assert shared sequence, calibration-only access, stable search/fixed/reject-all behavior, correct failure denominators, package compatibility, and report context.
- [x] Inject source/manifest/errata/tool/stage mutations and assert incompatible readback fails without overwriting completed outputs; verify unchanged readback and extraction cache reuse.
- [x] Audit package/report serialization and plots for synthetic private identifiers/paths. Test FVC legacy-report fallback and NIST blocked/incomplete report paths.
- [x] Run affected offline experiment, enrollment, calibration, linkage, evaluation, reporting, and artifact tests. Test source reads/decoding and bounded scheduling where required; do not invent benchmark claims.

**Definition of Done:** Both inputs reach the same scientific services; no shared processing module parses source names or branches on FVC versus NIST, and scientific/privacy invariants survive failure cases.

**Gate E:** AC-017 through AC-024, AC-029, AC-030 have shared-service evidence. Review dataset coupling before CLI completion and real-data execution.

**Dependencies:** Gates A–D.

**Parallelizable Work:** Report projection tests and mutation tests are independent after schemas stabilize; keep shared publication and orchestration changes serial.

## Phase 6: Argument-Only Switching, Documentation, and Offline Gates

**Goal:** Demonstrate the user-facing dataset switch and complete ordinary implementation checks.

**Tasks:**

- [x] Wire inspect/prepare/run and stage commands to the shared services. Retain root aliases, precedence, manifest-only behavior, resolved snapshots, explicit offline/partial controls, and actionable unsupported-backend errors.
- [x] Add parameterized public CLI/Python workflow contract tests over FVC and NIST, using the same harness and changing only input configuration. Deterministic test doubles may isolate orchestration, but never constitute real biometric integration evidence.
- [x] Update README, NIST example configuration, and affected contract docs to describe extracted-root preparation, CSV/device selection, NBIS-only support, source restrictions, and limitations.
- [x] Document two complete user-owned configurations so `fplink run --backend nbis --config "$FVC_CONFIG"` and the same command with `"$NIST_CONFIG"` differ by one argument value only. Do not require source edits or another pipeline script.
- [x] Run required lint/format/type/offline-test/build gates and focused scientific/privacy/coupling review. Resolve findings before genuine runs; record actual commands/results rather than inferring success from documentation validation.

**Testing Tasks:**

- [x] Test shared public stage sequence, artifact contracts, root/config overrides, missing-input diagnostics, failure accounting, and standalone package behavior across both dataset fixtures.
- [x] Review shared modules for dataset-name branches, hardcoded counts/paths/prose, duplicate orchestration, and adapter-specific source parsing. Check the single-argument-switch examples against CLI help and configuration validation.
- [x] Run `uv sync --locked --group dev`, `uv run ruff check .`, `uv run ruff format --check .`, `uv run ty check`, `uv run pytest -m "not integration"`, and `uv build` on the established Linux route. Record native host limitations separately.

**Definition of Done:** Shared CLI contract tests pass for both inputs, documentation reflects actual support, and all ordinary repository gates pass with coupling findings resolved.

**Gate F:** AC-001, AC-002, AC-025, AC-027, AC-028, AC-029, AC-030, AC-031 have implementation-level automated/review evidence. Genuine portions remain pending until Phase 7.

**Dependencies:** Gate E. Documentation may be drafted earlier, but executable commands and support claims follow implementation.

**Parallelizable Work:** Documentation proofreading and final privacy/coupling review are independent of running checks; avoid overlapping modifications while collecting definitive test evidence.

## Phase 7: Genuine Dual-Dataset Evidence and Research Handoff

**Goal:** Prove the same shipped workflow on real FVC and approved NIST input, including isolated template-only linkage.

**Tasks:**

- [x] Use caller-supplied archive/extracted/errata/tool/workspace parameters. Verify available resources/platform and selectively prepare approved b/d through the tested local import path. Preserve input hashes and notices; run experiments offline with read-only dataset mounts.
- [x] Run actual NIST inventory, validate selected image/checksum evidence, and record aggregate observed availability/exclusions for b/d. Generate the predetermined 40-person U/V explicit-pair manifest locally before extraction; retain it outside version control.
- [x] Run NBIS enrollment, calibration, standalone linkage, private evaluation, and aggregate reporting through the shared workflow. Record intended and successful counts, empirical calibration support, real metrics, failure status, hardware, and timing; investigate defects without tuning on test identities.
- [x] Run the existing genuine FVC smoke workflow through the same installed code and command contract, changing only configuration/input arguments. Preserve its exploratory finger-level limitations and record fresh regression evidence after shared-stage changes.
- [x] For both datasets, link copied finalized packages in a separate installed-wheel/container environment exposing only package, compatible tools, and output. Compare decisions to the original package runs and evaluate the actual isolated predictions privately afterward.
- [x] Verify source/archive immutability and artifact bindings. Record aggregate portable commands/results and limitations in `execution.md`; keep real source IDs, local manifests, images, templates, and signed URLs out of repository evidence.
- [x] Resolve review findings, rerun only checks justified by subsequent changes, attach actual proofs, and promote criteria to `verified` only when their automated/manual/genuine portions are fulfilled. Record upstream blockers explicitly and leave affected criteria pending.

**Testing Tasks:**

- [x] Use `FPLINK_RUN_INTEGRATION=1` with caller-supplied `FPLINK_NIST_ROOT`, `FPLINK_NIST_ERRATA`, `FPLINK_NBIS_BIN_DIR`, and separately configured FVC/workspace inputs. New NIST integration tests use the registered `integration` marker and the same production APIs; record their actual test selectors after implementation.
- [x] Execute integration tests in the established Linux container with network disabled after tools/data preparation. Verify planned versus actual protocol counts, standalone package isolation, calibration/test separation, failure denominators, parseable reports/plots, and before/after source hashes.
- [x] Review final evidence against all acceptance criteria. Report poor or partial results honestly; perfect matching is not a gate, and a fabricated or missing real run cannot pass.

**Definition of Done:** Genuine FVC and NIST workflow evidence, isolated-link predictions, immutable input checks, observed reports, and final review are recorded against the canonical criteria. All required ordinary checks remain passing for the final implementation.

**Gate G:** AC-021, AC-026, AC-027, AC-028, AC-031 have genuine/manual proofs, and every criterion has appropriate implementation evidence. A blocked required integration prevents claiming full Phase 5 completion.

**Dependencies:** Gate F and genuinely available approved data/NBIS tools. The downloaded archives are available, but their presence alone is not passing experiment evidence.

**Parallelizable Work:** Real FVC and NIST runs may use separate immutable workspaces after the code is fixed. Isolated-link verification follows each completed calibration/package. Keep final evidence reconciliation and criterion promotion serial.

## Parallelization Notes

Default execution is sequential, with one owner for changes to configuration, canonical contracts, protocol readers, and orchestration. Independent fixture/documentation work may proceed once its interface is fixed; phases do not mandate delegation. Shared-file coordination and explicit gates take precedence over speed. Never share mutable run destinations between validation runs.

## Phase Gate Summary

| Gate | Completion evidence | Required before |
| --- | --- | --- |
| A | Canonical adapter contract and unchanged FVC baseline | NIST production wiring |
| B | Safe local input, documented parser, provenance, inventory tests | Real archive preparation and manifest validation |
| C | Validated eligible pairs and CSV overrides | Main cohort allocation |
| D | Generic allocation, frozen intent, legacy/schema-2 readers | Enrollment and complete workflow |
| E | Shared scientific stages, integrity checks, failure/privacy/report tests | Public switching contract verification |
| F | Argument-only switch, docs, ordinary checks and review | Genuine final validation |
| G | Real dual-dataset and isolated-link evidence, reconciled proofs | Phase 5 completion claim |

## Requirements Coverage and Proof Updates

| Criteria | Primary delivery phase | Additional final verification |
| --- | --- | --- |
| AC-001, AC-002, AC-003 | Phase 2 | Phases 6–7 portable commands and source protection |
| AC-004, AC-005, AC-006, AC-007, AC-008, AC-009 | Phase 2 | Phases 3–4 pair identity; Phase 7 real inventory |
| AC-010, AC-011, AC-012, AC-013 | Phase 3 | Phases 4–5 frozen constraints; Phase 7 real selection |
| AC-014, AC-015, AC-016 | Phase 4 | Phases 5–7 immutable readback and actual cohorts |
| AC-017, AC-018, AC-019, AC-020, AC-022, AC-023, AC-024 | Phase 5 | Phases 6–7 public contracts and genuine execution |
| AC-021, AC-026 | Phase 7 | Actual isolated-package predictions and private evaluation |
| AC-025, AC-027, AC-028, AC-031 | Phase 6 | Phase 7 required genuine/manual proof portions |
| AC-029, AC-030 | Phase 1 | Phases 3–6 adapter-only rules and downstream coupling review |

All FR-001 through FR-011 remain canonical in `requirements.yml`. At planning completion attach the primary phase anchor and set design-covered criteria to `verified_plan`; this records delivery coverage only. Implementation adds code/test/execution proofs before advancing to `verified`.

Planning validation runs `verify_plan`, `master_validate --stage plan_present`, and `validate_work_item.py --check plan` from the installed harness skills. Independently audit nested FR/AC uniqueness, coverage, proof anchors, and status because the installed scripts do not fully enforce the nested schema. These document checks do not replace the implementation or genuine-data gates above.
