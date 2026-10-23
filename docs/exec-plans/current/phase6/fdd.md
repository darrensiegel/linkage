# Phase 6 — DeepPrint Integration and Backend Comparison - Functional Design Document

## 1. Executive Summary

Extend the existing staged experiment through a small backend registry and separate enrollment/scoring contracts. Prepare one immutable protocol and private identity assignment, then enroll, calibrate, link and evaluate independently for NBIS and DeepPrint. Source parsing remains entirely in dataset adapters: FVC and NIST switch through arguments/configuration only.

DeepPrint enrollment uses the pinned isolated CPU worker in bounded batches. Standalone scoring uses validated numeric templates and NumPy already available through the base stack, with no torch, model, images or truth. Add a comparison service that binds both analyses to the same protocol and reports original-cohort results plus an explicitly constructed common-successful view. Preserve old NBIS readers and bytes; new backend-aware artifacts use explicit schema versions.

This design is implemented. [execution.md](execution.md) records gates, review fixes, genuine dual-dataset/backend results and isolated installed-wheel verification; complete execution does not imply useful neural accuracy.

## 2. Requirements & Assumptions

Canonical scope is [requirements.yml](requirements.yml): 9 FR / 22 AC. Phase 5 remains complete and unchanged. Required initial platform is Linux x86-64 CPU; record emulation. GPU/MPS and other neural platforms remain unverified. No upstream asset changes, training, additional capture categories or interrupted-stage recovery are required.

| Requirement | Acceptance criteria | Design coverage |
| --- | --- | --- |
| FR-001 | AC-001, AC-002 | Shared preparation and registry, sections 4–5, 14 |
| FR-002 | AC-003, AC-004, AC-005 | Worker and preprocessing, sections 5, 9–10 |
| FR-003 | AC-006, AC-007 | Templates, immutable enrollment/cache, sections 6–8 |
| FR-004 | AC-008, AC-009 | Exact scoring and package isolation, sections 5–6, 12–13 |
| FR-005 | AC-010, AC-011 | Calibration/search, sections 4–6, 13 |
| FR-006 | AC-012, AC-013, AC-014 | Comparison support and receipts, sections 4–7 |
| FR-007 | AC-015, AC-016 | Performance and aggregate reports, sections 9, 11 |
| FR-008 | AC-017, AC-018, AC-019 | Compatibility, offline/status, sections 7, 10, 14 |
| FR-009 | AC-020, AC-021, AC-022 | Required verification, section 13 |

Dataset inputs remain current supported 500 DPI grayscale single-finger captures. Use adapter-provided capture geometry and metadata; no dataset-name branches or raw filename parsing in worker, backend orchestration or downstream stages. Cohort selection is metadata-only and precedes inference. Calibration and test people remain disjoint. Existing source snapshot capabilities continue to govern lifecycle checks.

## 3. Repository Context Summary

| Existing boundary | Required change |
| --- | --- |
| `datasets/adapters.py`, `preparation.py`, `protocol/selection.py` | Preserve canonical preparation; remove production NBIS-only backend validation without weakening dataset/protocol rules. |
| `backends/base.py` | Retain capture/template references; add backend protocols, neutral extraction metadata and scoring descriptors. |
| `backends/deepprint.py`, `workers/deepprint_worker.py` | Preserve pinned asset checks/feasibility; add versioned production jobs, arbitrary batch counts and per-input outcomes. Current worker assumes two images. |
| `backends/nbis.py`, `scoring.py`, `enrollment_cache.py` | Adapt existing NBIS implementation to common contracts, retain per-pair BOZORTH3 semantics and success-only cache. |
| `protocol/enrollment.py`, `stages.py` | Replace hardcoded NBIS resolution/markers with explicit backend selection and version-dispatched readback. |
| `protocol/export.py`, `attack.py`, `linkage.py` | Add discriminated template validators/scorers; current models accept NBIS only. |
| `protocol/calibration.py`, `evaluation.py`, `reporting.py` | Generalize backend binding, preserve pure search/calibration/evaluation rules. |
| `experiment.py`, `cli.py`, `config.py` | Backend loop, independent outcomes, batch/block options and comparison entry point. |

Phase 2 proved genuine 512-component inference on two FVC samples. It did not validate production batching, NIST accuracy or standalone neural attack packages. Phase 5 genuine NBIS evidence is a regression baseline, not Phase 6 completion evidence.

## 4. Proposed Design

### 4.1 Component Roles & Interactions

Add `backends/registry.py` as the only backend-name dispatch. It resolves an enrollment provider from verified resources and a template scorer from a package descriptor. NBIS wraps existing services; DeepPrint enrollment invokes its worker, while `backends/deepprint_scoring.py` loads numeric templates and scores without inference resources. No plugin framework is needed.

Shared services own slot traversal, cache lookup, stage publication, calibration projections, search and evaluation. Providers own preprocessing, template validation, fingerprints and score semantics. Add `protocol/comparison.py` for paired support, cross-analysis validation and comparative aggregate metrics; add comparison rendering alongside existing report functions. Dataset dispatch remains in existing adapters.

### 4.2 State & Data Flow

1. Resolve config; prepare inventory, protocol, intended slots, opaque identities and truth once.
2. For each requested backend, resolve resources independently, freeze its fingerprint and enroll the same slots. Publish original uncalibrated export plus failure evidence.
3. Build a calibration-only projection; score, fit and seal the backend decision before opening its test export. Finalize a separate test package, link it independently and evaluate privately.
4. Retain available backend results if the other blocks. Both requested successful workflows trigger comparison, followed by aggregate comparison reporting.
5. Seal an independent versioned workflow receipt, binding requested backends, each outcome and any comparison. Overall scientific success requires all requested stages and intended coverage complete.

`all` expands to deterministic order NBIS, DeepPrint. Thresholds are never shared. Fixed-threshold configuration must supply a per-backend value when both are requested; a legacy single value remains valid for single-backend runs. Search retains gallery maxima, stable opaque-ID ties, `>=` acceptance, explicit reject-all and nullable JSON-safe fields.

### 4.3 Lifecycle & Ownership

The prepared run owns immutable cohort/identity/source evidence. Backend attempts own independent extraction outcomes; analyses own sealed decisions and finalized packages; link/evaluation/report and comparison stages own fresh outputs. Adding a backend to an existing prepared run does not rewrite resolved preparation config or private identities. Its separate request records backend/runtime overrides and binds the original prepared receipt.

A second backend may be added even if absent from the preparation config: compatibility is checked against dataset/protocol/slot content, while requested execution backends belong to the new stage request. Changed source/protocol requires a new run. Strict resume reads completed matching artifacts only; interrupted attempts require new runs with successful cache reuse.

### 4.4 Alternatives Considered

Separate neural orchestration would duplicate scientific rules and violate dataset interchangeability. A full generic workflow engine adds unnecessary complexity; a registry and narrow protocols suffice. In-process torch would contaminate the base environment; retain the isolated worker. ANN and GPU deployment add no required scientific value here. Comparing independent successful cohorts hides coverage differences; use original-cohort metrics and explicit paired support instead.

## 5. Interfaces

Proposed service contracts preserve existing defaults; backend selection is explicit and keyword-only where added:

```python
extract_run(run_dir, overrides=None, *, backend="nbis") -> dict
calibrate_run(run_dir, options=None, *, backend="nbis") -> dict
load_enrollment(run_dir, *, backend="nbis") -> tuple
link_package(attack_dir, output_dir, runtime=None) -> dict
compare_analyses(run_dir, nbis_analysis, deepprint_analysis, output_dir,
                 *, resume=False) -> dict
```

The enrollment loader retains its existing prepared/protocol/manifest/resource/private-directory tuple for compatibility; schema-dispatched manifest models carry backend distinctions. Analysis paths determine backend for evaluation/report; an optional explicit selector must agree. Standalone link determines scorer from validated package content, never the current dataset configuration.

Backend contracts:

- Providers expose `fingerprint() -> dict`. NBIS keeps existing per-slot extraction/cache; DeepPrint `extract_slots(slots, source, private, cache, identity)` resolves successful cache entries then sends only uncached slots to one worker job. Both return ordered outcomes to shared enrollment publication.
- Registry-owned `validate_template(path, backend)` and the `TemplateScorer` protocol expose numeric validation and ordered `score_matrix` results. Ordered CSV retains existing columns and explicit failed comparisons; metadata discriminates backend/metric. Shared search consumes this neutral view.
- Descriptor includes backend name, template format/version, preprocessing recipe, encoder/tool identity, score convention and compatibility identity. Neural execution provenance additionally binds worker/lock/environment. Scoring software supplies a supported recipe version; it need not possess the encoder to validate the package's declared encoder identity.

Add CLI `compare --run-dir --nbis-analysis-dir --deepprint-analysis-dir --output [--resume]`; `run --backend all` calls the same service. Existing stage commands accept `--backend nbis|deepprint`; `all` is orchestration-only, so stage commands reject it actionably. `extract --run-dir --backend deepprint` adds the second backend without preparing another run.

Add `runtime.inference_batch_size` (positive, default 8), `runtime.score_block_size` (positive, default 256), `runtime.worker_timeout_seconds` (positive, default 1800), corresponding CLI overrides, and `calibration.backend_fixed_thresholds` keyed by backend. These are proposed operational defaults, not measured optima. `workers` continues to control CPU threads/NBIS concurrency; `device=auto` resolves to verified CPU. Reject unsupported CUDA/MPS before starting neural work.

Production worker job schema 2: operation `enroll`, verified source/checkpoint paths and identities, output directory, CPU threads, batch size and ordered `{slot_id, input_path, source_sha256}` entries. Paths/job diagnostics are private. Worker result schema 2 returns exactly one terminal outcome per input, opaque slot-relative template path/hash or a stable failure code, plus model-load/inference timings and runtime evidence; the parent measures validated template bytes and enrollment wall time. Parent checks unique complete input mapping, contained outputs, independent files, hashes and numeric validity. Missing/malformed results fail affected pending slots; do not manufacture templates. Keep the schema-1 two-image feasibility route compatible or adapt it explicitly through a tested wrapper.

Use upstream grayscale pad/resize helper with `fill=1.0`, 299-square output, no augmentation or contrast edits. Verify rectangular PNG handling against the actual helper and record that geometry adaptation for NIST; do not infer encoder accuracy from successful decoding. Catch per-image decode/preprocess failures before batching. A batch inference failure marks that batch failed and permits remaining batches; model-load failure blocks all pending slots. Worker crash/timeout leaves all unpublished outcomes failed; safely validated parent-published successes remain evidence only, with no silent attempt retry.

## 6. Data Model & Storage

Keep protocol schemas 1/2 unchanged. New neural extraction result schema 2 carries backend, status, source/backend/template hashes, byte size, cache evidence, error code and dimension/dtype; the enclosing private result row records slot ID/split/side. Recipe is bound in the backend fingerprint. NBIS keeps minutiae_count in its unchanged schema-1 results. Neural timing is measured at job/enrollment level, not inferred per image. Legacy schema-1 results remain readable as NBIS.

DeepPrint template is one little-endian float32 `.npy` array of shape `(512,)`, `allow_pickle=False`, with descriptor in the sealed enrollment/package metadata. Parse the bounded literal NPY header and verify exact geometry before allocating a 2048-byte payload. Reject object/structured types, wrong shape/dtype, trailing content, oversized headers/files, nonfinite/zero values and branch norms outside absolute tolerance `1e-4`; combined norm must match sqrt(2) within `2e-4`. Use bounded reads before loading; content hashes cover complete bytes. Published templates have opaque names, never source basenames.

Keep legacy NBIS uncalibrated export schema 1 and finalized attack schema 2 readers/writers. Introduce backend-discriminated schema 3 for new DeepPrint exports/packages, with explicit state `uncalibrated|finalized`; only finalized includes decision/policy. Strict union parsing rejects unknown fields/backend-format combinations. Preserve record/template hashes, intended/exported counts, compatibility identity and finalized package identity; omit private provenance, calibration people and paths. Package loader allowlists actual files including hidden entries.

Proposed additions follow established layout:

```text
RUN/
  enrollment.deepprint.json
  private/enrollment/deepprint/ATTEMPT/...
  attack/deepprint/...                       # uncalibrated
  experiments/deepprint/ANALYSIS/
    request.json, calibration/..., attack/deepprint/...
    links/RESULT/..., evaluations/EVAL/..., reports/REPORT/...
  workflows/WORKFLOW/{request.json,manifest.json,summary.json}
  comparisons/COMPARISON/
    request.json, manifest.json, metrics.json, report.md
    private/support.jsonl, private/paired-outcomes.json
```

Never add later backend files to an already sealed directory. Existing `workflow.json` stays immutable; new versioned workflow receipts reference it or newer stages without rewriting it. Schema-dispatch score metadata and enrollment manifests rather than widening strict old literals in place.

Comparison support algorithm, applied to test records only after both decisions are sealed:

1. Require the same prepared run/protocol/truth receipt and matching intended record IDs; validate each analysis's enrollment, decision, package, link and evaluation bindings.
2. Common gallery G is the intersection of successfully enrolled A record IDs. Candidate probes P intersect successfully enrolled B IDs.
3. Preserve original known/unknown membership from frozen truth. An originally known probe enters paired support only if its intended mate is in G; otherwise mark `mate_unavailable` and exclude from conditional paired metrics. Original unknown probes remain unknown. Never relabel a failed mate as unknown.
4. Restrict each backend's sealed original test score matrix to P×G; exact scores are reusable and do not require new encoder/NBIS calls. A probe with any failed/missing pair in either restricted matrix is excluded from both paired views with an explicit reason. Hash-bind source matrices and support; do not remove failed gallery entries adaptively based on score values.
5. Run shared search over G with each unchanged calibrated policy, then private evaluation on the identical surviving probes. Empty support is valid descriptive output with undefined rates and explicit no-support status, never evidence of quality or a complete scientific comparison.

Report original full-gallery metrics alongside paired metrics. State that paired gallery restriction changes the search problem and achieved error interpretation: these are fixed-policy descriptive comparisons, not newly calibrated matched-FPIR estimates. Keep all excluded intended records in original end-to-end coverage and report paired counts/exclusion reasons explicitly. No test threshold refitting or claim that calibration support equals paired test support.

## 7. Consistency & Transactions

Use existing guards, checked paths, staged bundles and hash-sealed manifests. Each backend gets its own start marker and output paths; a per-run backend publication guard prevents competing writers. Prepared run seal verification must distinguish sealed preparation inputs from later valid stage additions, preserving current semantics.

Fingerprint content in layers: immutable preparation identity; backend extraction identity; calibrated analysis identity; finalized package; link/evaluation receipts; comparison identity. A changed operational batch size records a different execution request, even where template compatibility remains scientifically identical. Environment changes invalidate neural extraction cache/readback. Source image changes retain per-slot failures; changed frozen metadata prevents enrollment. NIST workflow and FVC raw-independent readback retain their adapter capabilities.

Comparison publication is atomic and binds both source receipts, support algorithm version, matrix hashes, policies and private truth identity. Reports expose aggregate identities only. Strict resume verifies every binding and exact files before reuse; no mutation, automatic recovery or cross-run merge.

## 8. Caching Strategy

Generalize current success-only cache with backend namespace and content keys containing source SHA-256, geometry/DPI, preprocessing version, encoder/tools, worker/environment and numeric recipe. Validate cached bytes/descriptor before reuse; no failed-slot cache or zero-vector fallback. Cache hits still publish per-slot outcomes and preserve intended membership.

One model load serves each worker job's uncached slots. Do not persist the loaded model as a service. Comparisons reuse sealed scores by opaque ID mapping, never mtime or unverified CSV position; malformed or incomplete original scores remain explicit failures. No new threshold, inventory or cross-backend template cache.

## 9. Performance & Scalability Posture

Bound image/tensor memory by inference batch size. Parent job/result metadata scales with enrolled slots, not decoded image pixels. Neural matrix multiplication uses float32 with bounded probe/gallery blocks and streams ordered CSV; memory is O(block_size² + block_size×512), excluding bounded input metadata. Read/validate templates blockwise; never allocate the complete all-pairs matrix in RAM. Required exact pair count and disk output remain quadratic; no throughput guarantee is asserted.

Use fixed CPU thread settings and deterministic ordering. Record numerical tolerances for block/pair parity; near-threshold scientific outputs use the same score recipe throughout calibration and attack. Preserve NBIS exact per-pair calls and bounded concurrency; no claim of implemented gallery batching. Separate cache-hit wall time, model loading, inference, serialization, template loading, matching and total search. If acceleration is later supported, synchronize timings and validate parity before claiming support.

## 10. Failure Modes & Resilience

| Failure | Required behavior |
| --- | --- |
| Missing/pin-mismatched model or unsupported device | Block that backend before inference; retain independent NBIS evidence; no random embeddings or backend substitution. |
| Bad input or failed batch | Record affected intended slots, stable codes and private diagnostics; continue unaffected batches when safe. |
| Crash/timeout/malformed worker mapping | Terminate worker, reject unvalidated outputs, retain failed attempt evidence; no implicit retry or success. |
| Invalid/stale template | Reject cache/package or record failed scoring as appropriate; never emit a valid zero vector. |
| Inadequate calibration | Preserve supported reject-all or blocked decision; never fit using test people. |
| Missing backend/mismatched analyses | Emit blocked/incomplete comparison request status, no fabricated comparative metrics. |
| No paired support | Emit counts and undefined rates, report no-support; overall scientific success remains false. |
| Changed artifacts/configuration | Fail strict readback with actionable new-run guidance, preserve completed results. |

Resource partial-success options remain operational only. A requested two-backend run is nonzero if either blocks or intended scientific coverage is incomplete, even when partial reports are available. Available valid backend analyses remain usable independently.

## 11. Observability

Local artifacts only; no telemetry/feature flags. Structured private job logs include stage/backend, counts, batch boundaries, stable failure codes and elapsed times, never public source paths. Backend metrics include intended/enrolled/scorable/failed counts, actual template bytes, cache hits, hardware/device/threads and batch/block settings. Calibration records support, empirical FPIR and unknown resolution. Comparison records original/paired counts, mate/scoring exclusions, achieved errors, rank-1 and undefined denominators.

Render quality/coverage before speed. Separate setup from computation and emulated CPU from native measurements. Performance tables identify whether inference is fresh or cached and whether model loading is included. Public reports contain aggregate protocol/device/finger context, limitations and NIST acknowledgment, not private outcomes or raw identifiers.

## 12. Security & Privacy

Continue restricted trusted-checkpoint loading, source/checkpoint hashes, worker isolation, no-network inference, safe subprocess arrays, timeouts and contained paths. This is dependency separation, not a sandbox claim for arbitrary code. Never accept arbitrary pickle templates/checkpoints. Stage publication checks reject unsafe links, hardlinks, unexpected files and output path escapes.

Export only opaque test records, templates and required compatibility/policy metadata. Package-only scorer does not resolve resources, inspect run roots or load encoder assets. Calibration input/truth and comparison support/outcomes remain private. Template bytes are sensitive biometrics and remain local under dataset terms, including deletion obligations; opacity does not authorize publication. Real assets, source filenames, signed URLs and participant data stay out of repository fixtures and documentation.

## 13. Testing Strategy

Offline tests cover every AC in section 2 using synthetic numeric/metadata fixtures. These test semantics, not empirical encoder performance. Parameterize shared service/CLI contracts across FVC/NIST and both backend selections; inspect for dataset branches outside adapters. Test adding a backend to a frozen run without changing protocol/IDs/config bytes, separate guards, legacy seals and per-backend fixed-threshold validation.

Worker tests cover zero inputs, one input, short final batches, reordered/duplicate/missing results, mixed decode failures, batch failure, model-load failure, crash/timeout and bounds. Numeric tests cover object dtype, oversized files/headers, trailing data, shape/norm/finite checks, exact block/pair mapping/parity, ties and threshold boundaries. Use fake worker processes for orchestration; genuine opt-in inference validates actual tensors/preprocessing.

Hand-count comparison cases with disjoint extraction failures, failed known mates, unknown probes, reduced gallery, failed pairs, reject-all, empty support and undefined precision. Assert identical paired support for both backends, unchanged policies, explicit exclusions and original denominators. Calibration tests prevent access to test exports until decision sealing. Package attacks include hidden files, path/link tricks, incompatible encoders and private metadata leakage.

Required genuine opt-in evidence: both backends end-to-end on one frozen FVC protocol and one metadata-predeclared manageable NIST protocol, with read-only source mounts, source hashes, actual resources/platform and failures recorded. Reuse approved local data through environment/config parameters; no committed biometric fixtures. Compare actual worker output with inspected upstream branch/geometry/dot semantics and investigate poor quality without test tuning. Phase 2 feasibility cannot substitute.

Install the built wheel in a separate network-disabled container, mounting copied finalized DeepPrint package and output only. No source tree/raw/private/model/worker environment mounts. Assert scores/predictions parity with the original link, then evaluate those predictions privately in a separate environment. Run existing NBIS isolated linkage regressions too. Record float tolerances and investigate any decision disagreement.

Implementation gates: locked environment, Ruff lint/format, ty, offline pytest, wheel/sdist build, scientific/privacy review and opt-in genuine evidence. Architecture gates are the three harness checks plus an independent nested-AC/reference audit; no implementation test result is claimed by this design task.

## 14. Backwards Compatibility

Keep default NBIS commands and scientific behavior, original schema-1 FVC/schema-2 main protocols, schema-1 enrollment exports and schema-2 finalized NBIS packages. Old schemas are parsed strictly and normalized to internal views; do not rewrite historical bytes or silently add defaults to hashed identities. New optional config defaults must not alter old scientific config fingerprints on legacy readback.

New backend-aware extraction/workflow/score metadata versions are selected explicitly. Existing single-backend workflow.json readback remains supported; new workflows live separately. Existing NBIS filenames/default selectors remain valid; selection of DeepPrint changes paths through registry-owned descriptors. New comparison is additive. No source dataset migration, mandatory neural base dependency or dataset-specific orchestration is introduced.

## 15. Risks & Mitigations

- Strict models and hardcoded paths are pervasive: audit enrollment, stage loading, export/finalization, calibration, evaluation, report and workflow readback together; use typed normalized views.
- Neural geometry adaptation may perform poorly on NIST: record exact recipe, verify genuine inference and report honest quality, without selecting test captures by matching outcome.
- Float block operations can affect boundary decisions: keep one score recipe, test batch/block parity and preserve serialized finite scores; do not round before decisions.
- Common gallery changes the search problem: retain full-gallery results and label paired fixed-policy results with support and gallery-size changes.
- Architecture gates only inspect top-level ACs in the installed script: independently audit all nested criteria and do not mark unimplemented requirements verified.

## 16. Open Questions & Follow-ups

No blocking design questions remain. This FDD implements CPU-only initial production, schema-dispatched compatibility, backend-specific fixed thresholds, explicit staged backend addition and common-gallery fixed-policy comparison. Batch/block defaults are tunable and must be measured, not treated as performance evidence.

Phase 7 owns broader recovery, relocation/provenance hardening and handoff; Phase 8 owns Colab. New accelerators, ANN, additional datasets/categories and inferential confidence intervals require separate justified scope. All 22 criteria have implementation/verification proofs in requirements.yml and execution.md. Broader handoff remains separate Phase 7 work.

## 17. References

- [PRD](prd.md), [canonical requirements](requirements.yml), [roadmap](../../phases.md), [specification](../../../../linkage.md).
- [Architecture](../../../../ARCHITECTURE.md), [backend boundaries](../../../BACKEND.md), [operations](../../../OPERATIONS.md), [testing](../../../TESTING.md), [security](../../../SECURITY.md), [review](../../../CODEREVIEW.md).
- [Phase 2 genuine feasibility](../phase2/execution.md), [Phase 5 genuine implementation](../phase5/execution.md).
- [Current backend contracts](../../../../src/fplink/backends/base.py), [isolated worker](../../../../src/fplink/workers/deepprint_worker.py), [NBIS scoring](../../../../src/fplink/backends/scoring.py), [workflow](../../../../src/fplink/experiment.py).
