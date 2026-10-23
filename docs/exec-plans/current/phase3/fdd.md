# Phase 3 — Dataset Preparation and Enrollment - Functional Design Document

## 1. Executive Summary

Add canonical FVC inventory, deterministic frozen cohorts, fictional enrollment records, reusable NBIS extraction/scoring, and an explicitly uncalibrated test export. Reuse Phase 2 resource services and verified NBIS conventions. Keep source metadata and calibration enrollment private. Phase 4 owns thresholds, linkage decisions, evaluation, and reporting.

Use small typed Python services, CSV/JSON artifacts, and checked single-pair BOZORTH3 calls. No database, neural integration, or orchestration framework is needed.

## 2. Requirements & Assumptions

The [PRD](prd.md) and [requirements](requirements.yml) are authoritative. Scope is FVC DB1_B, smoke protocols, and NBIS CPU enrollment. Canonical grouping remains suitable for later person-level NIST support, without implementing it now.

Default protocol: 4 calibration fingers (2 overlap/1 A-only/1 B-only), 6 test fingers (4/1/1); 6 calibration and 10 test enrollment slots. Both distinct-impression/hash safeguards are mandatory. Explicit positive smoke counts may select fewer fingers; insufficient eligibility fails. Ignore inactive main-mode fractions when resolving smoke counts, but record which settings are effective.

Completed artifacts are immutable. A run has one published NBIS enrollment attempt; retries requiring new work use a new run and reuse validated successful cache entries. `--resume` only reopens an identical published result, including its incomplete status; general stage recovery remains Phase 7.

## 3. Repository Context Summary

| Existing boundary | Phase 3 action |
| --- | --- |
| `config.py`: `AppConfig`, smoke counts, source/runtime controls | Reuse merge/validation; add phase-specific checks without restricting bootstrap/doctor |
| `cli.py`: shared configuration adapter; inspect/prepare/extract placeholders | Dispatch inspect/prepare; separate extract from the shared calibrate placeholder |
| `datasets/fvc.py`: strict 80-image resource validation | Retain fetch behavior; add diagnostic per-capture inventory separately |
| `resources.py`: catalog, managed-input preflight, operation history | Reuse for acquisition/installation; factor narrowly named public preflight/source-resolution helpers where needed |
| `resource_io.py`: hashing, containment, atomic JSON, timed process groups | Reuse; add no-replace bundle publication in `artifacts.py` |
| `backends/nbis.py`: build/check and fixed two-image `verify` | Preserve feasibility API; share conversion/XYT helpers with a production adapter |
| `workspace.py`: immutable setup snapshot, input overlap rejection | Keep behavior; run preparation must not call workspace initialization on managed datasets |

Existing NBIS evidence establishes lossless `cjpegl`, default MINDTCT/BOZORTH3 coordinates, and checked single-pair scoring. It does not establish a batch API; no unverified batch flags enter this design.

## 4. Proposed Design

### 4.1 Component Roles & Interactions

- `datasets/manifest.py`: Pydantic capture/rejection/inventory models and deterministic CSV serialization.
- `datasets/fvc.py`: sorted, non-following diagnostic scan and DB1_B metadata; strict Phase 2 `validate/fetch` stay intact.
- `protocol/partition.py`: pure eligibility, seeded partition/capture choice, and invariant validation.
- `protocol/enrollment.py`: fictional records, frozen intent/truth, extraction orchestration, allowlisted test export.
- `backends/base.py`: template/result contracts; `backends/nbis.py`: concrete `NbisBackend` with fingerprint/extract/score-matrix methods. No registry or unused DeepPrint implementation.
- `artifacts.py`: typed run state, containment, digest manifests, exclusive guards, staged publication, and validated readback.
- `cli.py`: presentation and exit mapping. Services do not import Typer.

### 4.2 State & Data Flow

1. Validate phase-specific settings before resource/network/run mutations. Reject NIST, custom manifests, main mode, unsupported device/selection controls, and production backend selections other than NBIS.
2. Resolve one FVC source using Phase 2 precedence/conflict rules. An explicit external root is scanned diagnostically without strict registration; cached managed roots require valid catalog ownership. With no root, reuse/fetch through Phase 2; offline misses are explicit.
3. `datasets inspect` publishes a uniquely named inspection bundle under `work/cache/inventory/<id>/`, reporting accepted/rejected/missing counts. It creates no run/protocol and invokes no backend.
4. `prepare` inventories, selects eligible groups/captures, generates fictional records and private truth, and atomically publishes a fresh run. It does not install NBIS or extract templates.
5. `extract` loads and validates that run, obtains/checks NBIS through Phase 2, pins the actual backend fingerprint, attempts every intended slot, and publishes results plus test-only export. It never changes selection after failure.
6. The scorer reads copied template references with a separately supplied NBIS binary directory. It needs no run config, resource catalog, source root, truth, or protocol.

### 4.3 Lifecycle & Ownership

Preparation owns immutable selection and intent; extraction owns one immutable enrollment bundle and a final hash manifest. Source roots, inventory, protocol, and all non-exported run files are private local artifacts. Run ID and extraction attempt ID are random UUIDs; schema/selection versions are explicit. `run.json` remains the immutable preparation manifest; readers derive current state from the guard and final `enrollment.nbis.json`, without rewriting preparation history.

State is `prepared` → `extracting` → `enrolled|incomplete`. A persistent exclusive `.enrollment.guard` and staging directory identify interrupted work. Readers require the final enrollment manifest; they never infer completion from templates appearing on disk. No automatic stale-guard deletion or partial-output promotion.

### 4.4 Alternatives Considered

- Reusing strict resource validation for inspection hides per-file rejection reasons; keep resource acceptance and diagnostic inventory distinct.
- Rebuilding cohorts from successful extractions changes denominators; freeze intent before any extraction instead.
- Dense NumPy matrices and NBIS batch flags add dependencies/investigation for tiny FVC galleries; stream checked pair scores as CSV. Batch optimization remains a later measured change.
- Multiple editable enrollment attempts per run complicate export consistency; publish once and use a new run plus cache for retries.

## 5. Interfaces

Proposed Python contracts (new APIs, not claims about upstream interfaces):

```python
inspect_dataset(config: AppConfig) -> InventoryResult
prepare_run(config: AppConfig) -> PreparedRun
extract_run(run_dir: Path, overrides: ExtractionOverrides) -> EnrollmentResult
partition(records: Sequence[Capture], protocol: ProtocolConfig) -> FrozenProtocol

NbisBackend(bin_dir: Path)
backend.fingerprint() -> BackendFingerprint
backend.extract(sample: CaptureInput, output_dir: Path) -> ExtractionResult
backend.score_matrix(
    probes: Sequence[TemplateRef], gallery: Sequence[TemplateRef],
    output_path: Path,
) -> ScoreMatrixResult
```

`CaptureInput` contains a private source path/hash and canonical image metadata. `TemplateRef` contains only opaque record ID, template path/hash, and compatibility fingerprint. The scorer validates refs and never accepts `CaptureInput` or an entire enrollment/truth model. Bind paths against an explicit template root before constructing refs; reject escapes/symlinks and duplicate opaque IDs. Compatibility metadata is required, not optional.

`ExtractionResult`: success/failure, template reference if valid, minutiae count, error code, elapsed time, bytes, and private diagnostics. `EnrollmentResult`: intended/success/failed counts by split/side, completion, and artifact paths. `ScoreMatrixResult`: status, shape, ordered probe/gallery IDs, metric/fingerprint, CSV path/hash, and failed-pair count.

CLI additions retain existing spellings:

```bash
fplink datasets inspect --dataset fvc2002-db1-b --work-dir ./work [--dataset-root PATH | --archive PATH]
fplink prepare --config configs/fvc-smoke.yaml --work-dir ./work --seed 733
fplink extract --run-dir ./work/runs/RUN --backend nbis [--offline] [--resume]
```

Extract options become optional overrides, preserving run values when omitted: offline/resume/workers/device. They cannot change dataset, protocol, or capture selections. NBIS binaries/archive overrides come from the saved configuration; users choose them at prepare time. Operational overrides are saved separately before extraction. `--device` accepts cpu/auto only here; workers bound concurrent independent tasks. `--allow-partial` never suppresses enrollment failure: it is the existing optional-backend policy, not permission to redefine coverage.

Exit 0: successfully published inspection/preparation or complete enrollment; 1: operational failure or incomplete enrollment; 2: invalid/unsupported configuration. Inspection may exit 0 with explicit rejections if its diagnostic scan completed; zero accepted captures or unsafe/unreadable root is nonzero. Remaining experiment placeholders retain exit 3. No scoring CLI or linkage decisions are added yet.

## 6. Data Model & Storage

All new JSON records use `schema_version: 1` and reject unknown fields on read. CSV uses UTF-8, fixed headers, decimal integers, an empty field for null scalar metadata, and canonical JSON for `metadata_provenance`; readers restore typed nulls. JSON hashes use canonical serialization, excluding timestamps, absolute root locations, and timings from inventory/protocol identity.

**Capture records:** preserve every field in linkage.md section 6. For `101_1.tif`, use dataset `fvc2002-db1-b`, finger/group `fvc2002-db1-b:101`, sample `fvc2002-db1-b:101:1`, impression `1`. Subject, anatomical position, and encounter are null. Device ID is a dataset-qualified DB1 sensor label with publisher provenance; capture type is `single-finger`, without an invented plain/rolled/session claim. Store grayscale dimensions 388×374 and documented 500 DPI. Conflicting embedded DPI is rejected; absent embedded DPI uses documented dataset provenance.

Scan TIFF candidates with exact documented naming (101–110, impressions 1–8); reject unsupported image files and malformed names. Retain notices separately as non-capture files, never decode them as images. Reject all members of duplicate sample-ID or content-hash groups, rather than selecting the first encountered. Record unsafe links/special files without following/opening them. Preparation fails on unsafe entries; ordinary rejected captures reduce eligibility. The 80 expected keys generate explicit missing-capture diagnostics. Require at least two valid distinct impressions/hashes per eligible finger, even for one-sided membership, using a uniform pre-extraction rule.

**XYT validation:** require at least two rows of exactly four integers. Extraction checks `0 <= x < width`, `0 <= y < height`, `0 <= angle < 360`, and `0 <= quality <= 100`. Scoring rechecks row count/numeric shape, nonnegative coordinates, angle/quality bounds and hashes using the compatibility recipe; it never loads images to establish bounds.

**Selection:** sort qualified group IDs, shuffle using a versioned `random.Random` algorithm seeded by a SHA-256-derived seed/purpose value, then allocate calibration/test and membership counts. Shuffle each group's sorted captures through a separate purpose stream. Overlap selects two captures; one-sided groups select one. Validate disjoint groups and global selected-hash uniqueness. Record unused groups/captures and reasons. Partitioning consumes no backend state. Determinism is versioned and tested; it is not a claim of privacy or cross-interpreter permanence.

**Fictional records:** a fresh private 256-bit random nonce, independent of the public scientific seed, seeds separate streams for unique 128-bit opaque record/template IDs, fictional names, and independent A/B ordering. The nonce is not exported; stored bindings suffice for readback. Clearly fictional service labels are constant. Scientific cohorts/capture choices remain reproducible, while new runs receive unrelated IDs/names/order. IDs never embed finger/impression/split/rank. Save these bindings in the protocol and intent; do not regenerate after enrollment failures. Public-seed-derived identifiers or ordering would expose pairing ordinals and are forbidden; opaque records still do not anonymize biometric templates.

```text
work/cache/inventory/<inspection-id>/
  inventory.csv, rejected_samples.csv, inventory.json, config.resolved.yaml
work/cache/enrollment/nbis/<cache-key>/<entry-id>/
  template.xyt, result.json
work/runs/<run-id>/
  config.resolved.yaml, resources.lock.json
  inventory.csv, rejected_samples.csv, protocol.json, run.json
  private/source.json, private/truth.jsonl, private/enrollment_manifest.jsonl
  private/enrollment/nbis/<attempt-id>/
    request.json, results.jsonl, failures.jsonl, timings.json
    calibration/{a_records.jsonl,b_records.jsonl,templates/...}
    diagnostics/...
  attack/nbis/{a_records.jsonl,b_records.jsonl,score_config.json,templates/...}
  enrollment.nbis.json
```

`resources.lock.json` is a run-local snapshot, not a replacement for the workspace catalog. Preparation stores FVC provenance or a separately labeled diagnostic local-root inventory; it never falsely registers an incomplete root. Extraction adds actual NBIS provenance to its private attempt record without rewriting that snapshot. `private/source.json` holds the resolved root. Selected source paths/hashes live only in private run artifacts.

`protocol.json` freezes effective smoke counts, seed/algorithm version, inventory hash, eligibility/exclusions, group memberships, selected sample IDs/hashes, opaque IDs, and realized counts/prevalence. Default A/B sizes are 3/3 calibration and 5/5 test, with known-probe prevalence 2/3 and 4/5 respectively. `private/enrollment_manifest.jsonl` has one immutable intended row per split/side/opaque record. Intended-row fields are `record_id`, `template_id`, `split`, `side`, `membership`, `sample_id`, `source_sha256`, and the side-specific fictional field. Truth adds `finger_id`, nullable `subject_id`, and `subject_group_id`. Attempt rows join by record ID and add status, template reference/hash or null, backend fingerprint, failure code, elapsed seconds, and template bytes. Every intended slot has a terminal success/failure unless the whole attempt was interrupted.

Attack record fields are exactly `record_id`, `fictional_identity` (A) or `fictional_service_label` (B), and `template_ref`. Copy only validated `.xyt` files with independently opaque names; never raw/JPL/minutiae side files or private metadata. `score_config.json` allowlists schema version, backend/compatibility fingerprint, BOZORTH3 metric/direction/default-coordinate recipe, test intended/exported counts, `calibration_status: uncalibrated`, and `threshold: null`. It also carries a template-reference-to-output-hash map for copy integrity; these are template hashes, never source-image hashes. It contains no source hash, seeds, inventory identifiers, calibration records, or absolute paths. Phase 4 must supply genuine calibration before producing decisions.

## 7. Consistency & Transactions

Use a fresh same-filesystem staging directory and exclusive guard for each publication. Snapshot effective settings before mutation; validate containment, schema, counts, and output hashes before committing. Run-directory publication refuses an existing destination. Preserve the workspace setup snapshot and resource catalog; only explicit Phase 2 acquisition/bootstrap may update its own records under `.resources.guard`.

Extraction writes private attempt state first, with outcomes captured slot by slot. Publish copied calibration/test artifacts and `enrollment.nbis.json` last; that manifest lists hashes for every published output and terminal status. Incomplete but fully recorded attempts publish `incomplete` and exit 1. Crashed/disk-failed attempts without the final marker remain uncommitted. A guard serializes writers; a second invocation fails while active. Do not hold the resource guard throughout extraction.

Source hashes and binaries are checked before extraction; a changed selected capture is a visible failure for its original slot, never a replacement. Changed inventory/protocol/intent or backend after work starts invalidates the attempt. Prepare a new run rather than rewriting frozen scientific artifacts. A repeated invocation without `--resume` refuses an already published attempt; resume validates fingerprints/output hashes and returns its recorded status without retrying failures.

## 8. Caching Strategy

Cache key: SHA-256 of source content hash, extraction schema/recipe, expected geometry/DPI, default-coordinate settings, and NBIS fingerprint. Fingerprint actual `cjpegl`, `mindtct`, and `bozorth3` executable bytes/version outputs plus recipe/platform; do not rely solely on resource catalog identity or installation paths.

Successful entries require a matching key, validated XYT, and matching template/result hashes. Keep failed entries as explicit diagnostic records, never successful hits; a new run may retry them in a new uniquely named entry. Stage/publish entries under exclusive per-key guards and never replace valid entries in place. Corrupt entries are ignored/reported, not silently trusted or overwritten. Copy successful templates into runs; no cache symlinks or source hashes enter exports.

`--resume` compares frozen scientific inputs and current backend/output identity, permitting only recorded operational overrides. Offline/worker changes do not alter cohorts or scientific cache keys. No score-result cache, automatic interrupted-stage repair, or generic dependency scheduler is introduced.

## 9. Performance & Scalability Posture

FVC inventory is 80 small images; stream hashes/CSV and cap candidate files at the existing 20,000-entry safety boundary, with bounded decoding and exact accepted dimensions. Use `runtime.workers` to bound independent enrollment/pair tasks; stable artifact ordering must not depend on completion order. Record configured/actual concurrency.

Extraction reuses the current 120-second conversion/MINDTCT timeout. Pair scoring uses an explicit 120-second timeout and checked integer output. These are safety limits, not latency targets. Stream scores in deterministic row-major order as `probe_id,gallery_id,score,status,error_code`; failed scores are null/blank, never zero. BOZORTH3 zero is a legitimate observed score. Write shape/ID order and failure summary alongside CSV.

Empty input returns explicit `empty` status and shape (including N×0), without processes or invented matches. Singleton cases are ordinary 1×N/N×1 matrices. Duplicate IDs fail validation. Continue independent pairs after a pair failure, returning `incomplete`; globally invalid fingerprint/schema fails before scoring. Batch/list modes are deferred until their flags/order are inspected and parity-tested. No ANN, dense matrix dependency, or performance benchmark is required.

## 10. Failure Modes & Resilience

| Failure | Required behavior |
| --- | --- |
| Root/archive/URL conflict or unsupported production mode/backend | Fail before fetching, run creation, or backend execution |
| Invalid cached managed root | Name corruption/missing asset; no arbitrary workspace input bypass |
| Explicit incomplete external root | Diagnostic inventory without registration; prepare only if requested eligibility is satisfied |
| Unsafe path/link, duplicate capture, unreadable image | Reject/inventory deterministically; never follow unsafe paths or guess metadata |
| Insufficient groups/distinct hashes | Preserve inspection/exclusion evidence; no protocol reuse or silent count reduction |
| Missing NBIS prerequisites/offline cache | Phase 2 remedy; no global installs or neural fallback |
| Malformed/insufficient XYT or process failure | Failed original enrollment slot; attempt remaining slots |
| Tool/source change, corrupt published artifact, guard collision | Fail or require new run; preserve earlier results |
| Missing/corrupt scoring template | Explicit failed pairs/incomplete matrix; no negative-match fabrication |
| Output permission/disk failure | Preserve prior bundles; no final success marker |

## 11. Observability

Local structured summaries report inspection counts/reasons, protocol counts, intended versus successful enrollment by split/side, cache reuse, failure codes, elapsed time, template bytes, and output paths. Private diagnostics include checked commands, sanitized stderr, actual binaries/platform/device, and attempt configuration. Separate build/download timing from enrollment/scoring. No hosted telemetry, feature flags, or arbitrary percentage/throughput gates apply.

## 12. Security & Privacy

Reuse safe source/workspace overlap checks; factor managed-input preflight for inspection without registering malformed roots. Reject traversal and symlink components on both reads and writes, including every cache ancestor and loaded artifact reference. Recheck source bytes after extraction and before successful cache publication. Export scans include hidden directories without the generic resource-manifest exclusions. Keep source datasets immutable; validate selected hashes again at use. Do not export hard links to private artifacts.

Build attack exports from fresh allowlisted models, not dictionary subtraction. Audit the complete tree: regular files only, fixed filenames/schema, opaque template basenames, contained relative references, no raw conversions, source/truth fields, absolute paths, or calibration cohort. Compatibility hashes identify backend/tool configuration, not a capture. Dataset-derived template contents remain biometric artifacts and are not called anonymized or safe to share.

Isolation tests launch scoring with only a copied export, NBIS binaries, and a separate output directory; deny access to source/private roots and disable networking. The scorer may produce similarities for an uncalibrated package, but must not manufacture a threshold, decisions, or accuracy claims.

## 13. Testing Strategy

| Requirement | Criteria | Design verification |
| --- | --- | --- |
| FR-001 | AC-001, AC-002, AC-003, AC-004 | Manifest types/null round-trip; complete/incomplete FVC fixtures; rejection/duplicate/link/DPI tests; stable hashes |
| FR-002 | AC-005, AC-006, AC-007, AC-008 | Pure Hypothesis partition invariants; exact default counts; shuffled traversal/backend independence; insufficient/unsafe protocol cases |
| FR-003 | AC-009, AC-010, AC-011 | Deterministic opaque/fictional bindings; truth/intent joins; snapshot and frozen-denominator checks |
| FR-004 | AC-012, AC-013, AC-014, AC-015 | Mocked subprocess/XYT validation, source mutation and continuation tests; genuine extraction/coverage evidence |
| FR-005 | AC-016, AC-017 | Standalone template-only matrix; ordered integer scores, empty/singleton/failure cases; single-pair parity |
| FR-006 | AC-018, AC-019, AC-020 | Recursive allowlist/path audits, inaccessible private/source isolation, calibration exclusion, null-threshold/incomplete export checks |
| FR-007 | AC-021, AC-022, AC-023 | Cache/pin invalidation, atomic failure/guard/collision tests, offline boundaries, CLI precedence and Phase 1/2 regressions |
| FR-008 | AC-024, AC-025, AC-026 | Required toolchain/review, genuine opt-in FVC integration, documented commands/evidence and honest platform limits |

Synthetic image fixtures must have distinct content unless testing duplicate rejection; Phase 2 fixtures intentionally reuse some pixel patterns and cannot establish valid Phase 3 cohorts unchanged. Unit tests block networking and need no NBIS or biometric data. Test operational overrides with explicit false values; preserve calibrate's placeholder while splitting its current shared handler from extract.

Opt-in integration prepares all ten genuine FVC fingers and attempts all 16 enrollment slots. Require successful templates supporting at least a 2×2 matrix with a genuine distinct-impression pair and an impostor pair, independently check BOZORTH3 cell ordering, and score the copied test export without raw/truth access. Record coverage/failures, fingerprints, commands, actual CPU platform/emulation, and timings; no perfect-match or accuracy criterion. Missing assets leave integration pending, never fabricated.

Implementation gates: locked uv setup, Ruff lint/format, ty, offline pytest, uv build, repository review, and requirements/work-item validation. Audit all 26 nested ACs and proof paths explicitly: the installed traceability script only inspects top-level ACs and cannot establish nested coverage alone. Design validation claims architecture coverage only.

## 14. Backwards Compatibility

Keep bootstrap/doctor/fetch and Phase 2 feasibility signatures/status semantics. Retain `workspace init` snapshot behavior; new run APIs own their own layout instead. Shared helpers may be factored only with existing regression coverage. Do not require neural packages, NumPy, pandas, or a GPU for these services; stdlib CSV/JSON, Pillow, and existing Pydantic suffice.

`datasets inspect`, `prepare`, and NBIS `extract` intentionally replace placeholders. Phase-specific validation must not reject valid settings for unrelated existing commands. For FVC, reject explicit unsupported anatomical/device filters; the inherited default capture-type list is inactive and recorded as such, not used to invent plain/rolled metadata. `run`, `calibrate`, `link`, `evaluate`, and `report` stay exit-3 placeholders. No migration or external issue tracker is required.

## 15. Risks & Mitigations

- Enrollment isolation weakened by convenience paths: use copied allowlisted templates and test with unavailable private roots.
- Successful subset mistaken for the cohort: preserve immutable intent/truth and publish test completeness counts plus private failures.
- New source/binary mutates cached identity: hash current bytes and validate outputs before reuse; require new run when inconsistent.
- Tiny galleries encourage overclaiming: label this enrollment/scoring feasibility; Phase 4 must calibrate independently.
- Resume scope expands: one published attempt per run, strict validated readback, and new-run retries keep recovery explicit.

## 16. Open Questions & Follow-ups

No blocking architecture questions remain. Detailed slice design may refine model names without changing these boundaries. Batch/list flags are deliberately deferred; checked single-pair calls are the implemented baseline to plan against.

Phase 4 adds calibrated decision configuration, template-only linkage, evaluation, basic reports, and complete `run` orchestration. Phase 5 adds local NIST parsing/custom manifests and person-level grouping. Phase 6 adds DeepPrint enrollment/comparison. Phase 7 may add safe retry/version selectors and broader resume. Phase 8 converts validated services to Colab. Implementation and genuine integration are complete; see [execution](execution.md). The implemented API adds a keyword `workers` to score_matrix, template output hashes to export config, and private entropy for record bindings/order. Serialization tests share inventory tests; cache tests share backend enrollment tests. Source integrity is rechecked after extraction and before cache publication.

## 17. References

- [PRD](prd.md), [canonical requirements](requirements.yml), and [roadmap](../../phases.md).
- [linkage.md](../../../../linkage.md), sections 3–4, 6–8, and 11–13.
- [Phase 2 investigation](../phase2/investigation.md) and [execution evidence](../phase2/execution.md).
- [Architecture](../../../../ARCHITECTURE.md), [design principles](../../../DESIGN.md), [core beliefs](../../../design-docs/core-beliefs.md), [stack](../../../STACK.md), and [tooling](../../../TOOLING.md).
- [Testing](../../../TESTING.md), [security](../../../SECURITY.md), [operations](../../../OPERATIONS.md), and [review](../../../CODEREVIEW.md).
