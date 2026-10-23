# Phase 5 — NIST Dataset Support - Functional Design Document

## 1. Executive Summary

Add a local SD302 adapter and generic group-level selection alongside the existing FVC adapter. Both datasets MUST run through the same commands, orchestrator, and shared processing services; switching is configuration/argument-only, with no source edits. Feed their canonical captures into the same enrollment, calibration, package-only linkage, evaluation, and reporting stages. All data locations come from CLI/YAML; there is no sibling-directory search or download dependency.

Use publisher-provided 500 DPI single-finger PNGs in b/d. Preserve original archives/images; do not add resampling or segmentation. Add a small explicit local extraction command because the approved files remain archived and the generic extraction helper currently limits expanded input to 4 GiB, below the inspected b archive's expansion. Keep the default limit for other resources.

This document defines the implementation contracts; [execution.md](execution.md) records actual implementation, checks and genuine-data evidence. All acceptance criteria are mapped below; proposed interfaces are application contracts, not claims about upstream APIs.

## 2. Requirements & Assumptions

The [PRD](prd.md) and [canonical requirements](requirements.yml) govern scope. Support NBIS CPU production only; DeepPrint production remains Phase 6. Preserve person-disjoint calibration/test groups, distinct physical acquisitions for overlap, immutable intended denominators, and calibration-only threshold selection.

Initial automatic parsing accepts baseline U/V rolled, baseline R/S supplied slap segments, and auxiliary flat K/L/M/P plain captures. Existing 1000 DPI representations may be inventoried but are excluded from enrollment; 500 DPI publisher versions are used. Unspecified encounters remain null. Default finger is right index; no multi-finger fusion or demographic analysis.

Local read-only architectural inspection confirmed b/d directory shapes, PNG header examples, publisher notices, checksum sidecars, and an erratum affecting R thumb segmentation labels. Header examples establish format feasibility only; full readability, checksum validation, eligible counts, and performance await implementation. No real participant IDs or filenames are included here.

## 3. Repository Context Summary

| Boundary | Current behavior | Phase 5 change |
| --- | --- | --- |
| `config.py`, `cli.py` | NIST root/manifest/device fields and root alias already exist | Normalize manifest-only base, add documented extraction/errata controls; enforce NBIS production scope |
| `datasets/preparation.py` | FVC-only validation and inventory resolution | Dispatch FVC/NIST; separate source checks from backend requirements |
| `datasets/manifest.py` | Canonical captures; FVC-only summary text | NIST summary and explicit provenance; retain canonical fields |
| `protocol/partition.py` | `fvc-smoke-v1`, schema 1, 4/6-finger smoke groups | Separate `group-main-v1` selector and schema 2 reader/validator |
| `protocol/enrollment.py` | Frozen slots, private truth, strict readback | Pass dataset selection settings, NIST source scope, protocol union readback |
| `backends/nbis.py` | Checked 8-bit grayscale 500 DPI extraction | Retain preprocessing; validate NIST sources before conversion |
| `evaluation.py`, `reporting.py` | General metrics with FVC-specific limitations | Dataset-specific aggregate context and limitations |
| `resource_io.py` | Safe extraction, 4 GiB expansion limit | Caller-bounded extraction limit with unchanged default |

Reuse `artifacts.py`, `protocol/stages.py`, calibration/search/export/linkage, and success-only extraction cache. No registry framework, database, network service, new scientific library, or neural dependency is needed.

## 4. Proposed Design

### 4.1 Component Roles & Interactions

- `datasets/nist.py`: deterministic walk, path classification, documented filename parsing, image validation, checksum comparison, and rejection accounting. Return canonical `Inventory`; never select cohorts using scores.
- `datasets/nist_manifest.py`: strict CSV load, metadata reconciliation, and optional A/B pair constraints. Resolve only contained local files and retain operator provenance.
- `datasets/preparation.py`: source resolution and dataset dispatch. NIST requires extracted root or manifest-derived base and never calls dataset fetch. Inspection does not require an installed backend.
- Dataset adapters resolve source-specific filters, acquisition representations, physical-finger pairs, eligibility, and grouping metadata.
- `protocol/selection.py`: dataset-agnostic main allocation over canonical eligible groups/pairs; apply configured fractions, allocate groups, and emit versioned frozen intent. Existing smoke allocation remains a selectable strategy. Neither strategy parses source filenames or branches on dataset names.
- Existing protocol stages: consume frozen captures/templates, retain failure accounting and export allowlists. Add only version dispatch and aggregate NIST context.
- `datasets/local_import.py`: explicit local archive preparation using the existing safe extractor and atomic publication. It does not download, enroll, or merge into source directories.

### 4.2 State & Data Flow

Caller supplies approved archives → explicitly prepares b/d into a separate extracted root → inspect writes private local inventory/rejections → filters and optional CSV pair choices form eligible people → freeze main protocol → NBIS enrollment → calibration split only → finalized test package → standalone link → private evaluation → aggregate report.

Inventory does not require pair eligibility; a run does. Keep unsupported candidates in rejection evidence even when a manifest selects a smaller cohort. Manifest-only execution inventories its referenced files; root plus manifest inventories the root, then applies the manifest allowlist. Neither mode silently substitutes captures absent from the manifest.

### 4.3 Lifecycle & Ownership

Caller owns approval, local originals, supplied errata, and access restrictions. Preparation owns a fresh derived destination; workspace owns inventories, frozen runs, cache, private metadata, and results. Reject overlap between workspace and inputs using existing preflight safeguards, including the manifest-derived base. Dataset artifacts are not registered as downloadable resources.

Each run owns immutable selection and intended membership. Retry failed enrollment through a new run and compatible success cache. Completed readback remains readback, not interrupted-stage repair.

### 4.4 Alternatives Considered

Direct archive streaming would spread ZIP paths and lifetime handling through enrollment/cache; choose extracted roots to match the specification and existing source interface. Requiring unrestricted `unzip` would omit repository archive checks; choose an explicit local helper with bounded expansion. Building a generic dataset plugin system is unnecessary for two adapters; use small dispatch functions. Resampling 1000 DPI data would add an unverified preprocessing recipe; select publisher 500 DPI representations instead.

## 5. Interfaces

### Local input and extraction — AC-001, AC-002, AC-003

Existing inspect/prepare/run options continue to use `--dataset nist-sd302 --nist-root PATH` or YAML `dataset.root`. `--dataset-root` is an alias; conflicting explicit roots fail. Existing CLI values override YAML. No directory defaults or discovery are added. Relative config paths retain existing current-working-directory semantics. With manifest but no root, use the manifest's parent as the effective root, persist it and `dataset.inventory_scope=manifest` in resolved configuration, and enforce the same preflight checks. Explicit-root input defaults to `inventory_scope=root`.

Proposed explicit preparation command:

```bash
fplink datasets unpack-local --archive "$SD302_ARCHIVES/sd302b.zip" \
  --output "$SD302_EXTRACTED/b" --max-expanded-bytes 8589934592
fplink datasets unpack-local --archive "$SD302_ARCHIVES/sd302d.zip" \
  --output "$SD302_EXTRACTED/d" --max-expanded-bytes 1073741824
fplink datasets inspect --dataset nist-sd302 --nist-root "$SD302_EXTRACTED" \
  --errata "$SD302_ARCHIVES/ERRATA_SD302.txt" --offline
fplink run --config configs/nist-main.yaml --backend nbis \
  --nist-root "$SD302_EXTRACTED" --nbis-bin-dir "$NBIS_BIN" \
  --errata "$SD302_ARCHIVES/ERRATA_SD302.txt" --offline
```

Variables are caller supplied. The output must be fresh, outside the archive input directory and workspace inputs; staging is a sibling of output. Prepared images live below the published `content/` tree; a local receipt sits beside it. Extract each archive separately; shared `images/` prefixes therefore cannot overwrite another subset. Validate every member before any extraction, retaining current traversal/link/special-file/duplicate/member-count checks. Add `max_bytes` as an explicit positive keyword to `extract_archive`, defaulting to its existing 4 GiB value; the wrapper passes the requested expansion budget. Keep per-file and total limits bounded by that value and retain `MAX_MEMBERS`. The archive SHA-256 and derived tree manifest go in the prepared destination's local receipt. An expected SHA-256 may be supplied with `--expected-sha256`; otherwise the receipt labels its digest as locally computed, not authenticated. Preserve notices and sidecars. Never extract into or rewrite originals; ZIP-only inspect fails with preparation instructions.

Add optional `dataset.errata: Path | None`, with `--errata` override on NIST inspection/preparation/run. Hash and preserve its content privately with provenance. Missing errata produces an explicit notice, not a claim that errata were checked. Genuine integration supplies the approved errata. Do not implement free-text correction inference.

### Parser and services — AC-004, AC-005, AC-006, AC-007, AC-008, AC-009

Proposed service contracts:

```python
inventory_nist(root: Path, *, errata: Path | None = None) -> Inventory
load_nist_manifest(path: Path, root: Path, inventory: Inventory | None) -> NistSelectionInput
prepare_dataset(config: AppConfig, inventory: Inventory) -> PreparedDataset
select_groups(data: PreparedDataset, protocol: ProtocolConfig) -> FrozenProtocolV2
```

`resolve_inventory` keeps its current `(root, inventory, provenance)` return. Store manifest pair constraints in typed dataset-preparation input; adapters resolve them to canonical eligible pairs before generic selection; never encode them in image pixels or rely on record order. Add a `prepare_selection(config, inventory)` entry point that resolves the dataset adapter once, obtains `PreparedDataset`, and selects allocation by declared protocol strategy; FVC smoke retains its existing selection semantics.

Accept an arbitrary wrapper directory around an `images` tree, including separate b/d destinations. Match complete relative suffix shapes, not substring guesses:

| Path below `images/` | Filename tokens | Canonical capture type |
| --- | --- | --- |
| `baseline/{U,V}/{500,1000}/roll/png/` | `SUBJECT_DEVICE_PPI_roll_FRGP.png` | `rolled` |
| `baseline/{R,S}/{500,1000}/slap-segmented/png/` | `SUBJECT_DEVICE_PPI_slap_FRGP.png` | `plain` |
| `auxiliary/flat/{K,L,M,P}/500/plain/png/` | `SUBJECT_DEVICE_500_plain_FRGP.png` | `plain` |

Parse subject as an eight-digit string without losing leading zeros, device from the allowlist, numeric DPI and two-digit FRGP. Require filename/path agreement. FRGP 01–10 maps to right thumb/index/middle/ring/little then left thumb/index/middle/ring/little; do not admit composite codes or palms. Supplied segments are distinguished by directory even though their filename token remains `slap`. This follows TN 2007 section 5.1 and the inspected publisher layouts; new patterns require fixtures and explicit parser version updates.

Reject unsupported distributions, original slap directories, photographs, latent/EBTS/palm/challenger captures without decoding them. Check known metadata files separately from image candidates. For supported images stream SHA-256, validate full grayscale PNG decoding one image at a time, compare dimensions, and reconcile filename/path DPI with PNG pHYs when present. Allow rounding within 1 DPI for isotropic physical-resolution metadata; absent pHYs is acceptable with authoritative documented filename/path DPI. Conflicts or unsupported bit depth/color are rejections. Select only 8-bit `L` at 500 DPI for NBIS; 1000 DPI is an explicit ineligible representation, never silently resampled.

Parse publisher checksum sidecars as untrusted CSV. Inspected b/d files use headers `sha256,filename`, with one b table using `checksum,filename`; accept exactly those two dialects, 64 hexadecimal digest characters, and unique basename references resolved beneath the adjacent `png/` directory. Reject absolute/separator/parent references and compare supplied hashes. Missing checksums produce provenance notices; mismatches reject the affected file, malformed/conflicting checksum tables block that directory rather than silently ignoring them. Preserve notice/version and errata hashes in private source provenance. Unknown paths stay rejected/ambiguous; no release-wide count assertion.

The supplied errata identifies an R segmented-thumb label swap. Automatic selection conservatively excludes R FRGP 01/06 across people with reason `segmented thumb errata requires explicit correction`. A local manifest may correct a specifically documented affected acquisition with old/new position, errata hash, and reason in provenance; it cannot assert the known swapped label is already correct. Other known patterns are not automatically relabeled. Any newly discovered enrollment erratum blocks the affected selection until explicitly resolved. Actual participant identifiers remain in local evidence only.

### Dataset-agnostic workflow contract — AC-028, AC-029, AC-030, AC-031

Dataset resolution occurs once at the preparation boundary using a small mapping from dataset name to adapter. Adapter responsibilities are local acquisition/import policy, filename parsing, metadata validation, capture pairing/eligibility, source verification, and dataset defaults/limitations. Declare these through `PreparedDataset`: canonical inventory, eligible group/pair records, split unit (`person` or `finger`), protocol defaults, aggregate report context, and private source fingerprint. Eligible pairs carry group ID, physical finger ID, and canonical A/B captures. No shared stage needs to know a source filename convention.

Shared configuration-driven orchestration, group allocation, enrollment, extraction/cache, calibration, export, linkage, evaluation, reporting, publication, and fingerprint validation MUST NOT branch on `fvc2002-db1-b` versus `nist-sd302`. Select behaviors by typed canonical data, declared capabilities, explicit protocol mode, backend compatibility, and schema version. Dataset-specific source revalidation goes through the adapter boundary; reports consume frozen context rather than looking up dataset-specific prose. Schema compatibility readers may identify legacy versions to normalize their fields, but are not a second workflow. Do not copy the FVC pipeline into a NIST pipeline.

Smoke/main counts and finger/person split units differ legitimately. Adapters declare those differences; the shared allocator enforces group separation and pair consistency without assuming that a group is always a finger or always a person. Preserve existing FVC smoke outputs and readback while extracting reusable code only where this contract requires it. Backends validate geometry/DPI/template compatibility rather than dataset identity.

With local data/tools and complete user-owned configuration files prepared, the supported switch is exactly one argument value:

```bash
fplink run --backend nbis --config "$FVC_CONFIG"
fplink run --backend nbis --config "$NIST_CONFIG"
```

Each configuration declares its dataset, portable caller-selected input location, and valid protocol settings. Equivalent `--dataset` plus input/protocol overrides are supported by the same command. A NIST root remains required; argument-only switching does not imply hidden root discovery or automatic restricted downloads. README must explain this once for the shared workflow and show both configurations.

Parameterize workflow contract tests across both datasets through the same public APIs and CLI harness, changing only configuration/adapter fixtures. Assert the same prepare → enroll → calibrate → link → evaluate → report stage sequence, artifact contracts, failure behavior, and template-only boundary. Keep genuine opt-in FVC and NIST evidence separate by input but run both through that same workflow. Code review explicitly checks for downstream dataset-name branches, duplicate orchestrators, source-path parsing outside adapters, and dataset-specific report logic.

## 6. Data Model & Storage

### Canonical capture and acquisition identity — AC-007, AC-008, AC-009

Retain `Capture` fields and their CSV shape. For NIST:

- `dataset_id = nist-sd302`; `subject_id` and `subject_group_id = nist-sd302:person:SUBJECT`.
- `finger_id = SUBJECT_NAMESPACE:finger:POSITION`; every side for an identity must share this physical finger.
- `impression_id` identifies acquisition: dataset/person/device/source capture kind/physical position. Exclude DPI and encoding/representation from this key. Encounters, if documented by overrides, extend the key; they are otherwise null.
- `sample_id` extends acquisition identity with DPI and representation (`roll`, `slap-segmented`, or `plain`). Duplicate same-representation IDs across wrapper directories are rejected, not silently picked by path order.
- `metadata_provenance` records parser version, subset, source capture token, representation, DPI authority, checksum status, and any field overrides with evidence. It contains string values as the current model requires.

A DPI variant cannot count as another impression. A hash duplicated under different acquisition IDs is also invalid for selected enrollment. Hash duplicate groups are excluded before allocation, with reasons, rather than selecting one based on future match results. Current FVC metadata is not reinterpreted. Adapters supply a canonical summary/context with known people, physical fingers, captures, distributions, duplicate/unsupported counts, and local exclusions. Shared inventory writers render those fields without dataset-name branches; FVC retains its existing identity-unit text as adapter metadata.

### CSV override — AC-012, AC-013

UTF-8 CSV, one row per candidate image. Required headers are all canonical `Capture` columns; nullable fields may be blank and `metadata_provenance` is a JSON object of strings. Additional allowed columns are `pair_id` and `side`; reject unknown or duplicate columns. Dimensions, hashes, and DPI are assertions verified against local content, not trusted replacements. Device IDs must be known supported enrollment devices, category provenance must agree with documented paths, and encounter assertions require explicit evidence. Dataset must be `nist-sd302`; person and physical finger must be known. For documented paths, parser metadata is authoritative unless an explicit evidence-backed override resolves a conflict. For renamed/ambiguous paths, require provenance identifying b/d enrollment origin, supported representation, capture kind, and source of person/finger/device/DPI/acquisition assertions. Overrides cannot admit unsupported biometric categories or establish sessions from device names.

Both `pair_id` and `side` are blank for automatic pairing, or both populated (`side` is `a` or `b`). Each explicit pair has exactly two rows, one per side, with one physical finger/person and distinct acquisitions/hashes. At most one explicit pair per selected physical finger; reject mixture of explicit and unpaired candidates for that finger. An explicit pair is the sole pair for that finger. Missing files, repeated rows/IDs, orphan sides, cross-person pairs, filter conflicts, stale assertions, and missing required provenance fail with CSV row diagnostics. Known parser rejections corrected by the manifest remain visible as `resolved by explicit override`; unsupported-category and unsafe-path rejections cannot be cleared.

Manifest defines an allowlist of candidate captures and pairs, not split or overlap membership. A-only/B-only identities consume the matching side of their selected pair; membership is assigned independently by the frozen protocol. Unknown people never enter main mode. Root-plus-manifest inspection reports full root counts and selected counts separately; manifest-only reports referenced scope explicitly. Hash raw manifest bytes for provenance and canonical rows for selection identity.

### Selection and protocol — AC-010, AC-011, AC-014, AC-015, AC-016

Normalize default `finger_position=right_index` for NIST; accept only documented named positions. Apply capture-type and device filters first. Every eligible person needs the selected physical finger and a valid ordered pair, including people later assigned A-only/B-only, to avoid changing population eligibility by membership. Record exclusions for missing position, invalid/unknown metadata, duplicate hashes, unavailable requested device, errata, or fewer than two independent acquisitions.

If neither device is constrained, enumerate ordered eligible device pairs and choose greatest person coverage, breaking ties lexicographically by `(a_device,b_device)`; one constrained side limits enumeration. This uses metadata only. Explicit pair rows must conform to the resolved global pair; a conflict fails rather than replacing the pair. If both devices are fixed, use that pair or fail. Same-device needs genuinely distinct acquisitions; the current documented b/d filenames generally provide one acquisition per device/finger, so it must not succeed by using two DPI variants. Within a person's remaining candidate pairs choose the lexicographically first tuple of acquisition IDs then sample IDs. Record requested/resolved device rules and actual distributions. Changing input/filters creates new selection identity.

Sort eligible person IDs, seeded-shuffle using purpose-separated scientific RNG, then allocate calibration/test by Hamilton largest remainders over `[fraction,1-fraction]`; ties favor calibration. Allocate each split union by the same method over overlap/A-only/B-only, with ties in that order. Use decimal representations of configured fractions for reproducible arithmetic. Never rebalance empty groups: fail with required/available counts and an explicit custom-configuration suggestion. At default fractions, a 40-person cohort yields 12 calibration (7/3/2) and 28 test (17/6/5); known B prevalence is 7/9 and 17/22. These are allocation examples, not measured data results.

Shuffle each split for membership with purpose-separated RNG, assign exactly one finger/pair per person, then create opaque records using existing private entropy and independent side ordering. Scientific reproducibility excludes opaque IDs/names; those must remain unrecoverable from public seeds. Freeze requested/realized counts, selected pairs, exclusions, parser/selection versions, manifest fingerprint, and actual device rule before any extraction.

Introduce `FrozenProtocolV2(schema_version=2, selection_version=group-main-v1)` with the existing groups/slots/counts shape plus explicit settings/source-selection fingerprint. Groups hold person group IDs, slots retain capture finger IDs. Keep `FrozenProtocol` schema-1 behavior and serialization unchanged; `load_protocol` dispatches on schema and returns a typed union. V2 validation checks split and membership uniqueness, all-person grouping, one finger/person, correct side counts, same-finger overlap, unique IDs/hashes/acquisitions, device rules, and recomputed realized counts. All protocol loaders, enrollment/stage readers, and analysis consumers use version dispatch. No migration or rewriting completed artifacts.

### Run and report context — AC-017, AC-018, AC-019, AC-020, AC-022, AC-023

Keep existing run/enrollment/stage schemas where their shapes remain valid and hash all new preparation artifacts. Private `source.json` records NIST scope and metadata provenance instead of FVC smoke text. Inventory, protocol, truth, source metadata, and resolved config are private local artifacts even where current filenames sit at run root; they are never exported wholesale.

Add a small aggregate dataset-context projection consumed by evaluation/reporting: dataset ID, split/identity units, selection version, person/finger/capture counts, selected device/capture/DPI distributions, exclusion counts by reason, and empirical limitations. It is supplied by the adapter and frozen with the run, and contains no person IDs, example source filenames, paths, or private provenance blobs. Shared evaluation/reporting renders these declared fields without checking dataset names. A legacy-artifact reader normalizes old FVC evaluations without this projection into the same context contract. Test report plots/titles and blocked-report paths as well as Markdown prose to remove false FVC/NIST statements.

## 7. Consistency & Transactions

For AC-018, AC-019, AC-022, retain the existing ordering and sealed stages: source/config checks → protocol freeze → enrollment attempt → calibration-only decision → separate calibrated package → predictions → private evaluation/report. Fitting still uses search maxima, default target 0.01, deterministic ties, fixed-policy labels, and reject-all; no NIST-specific calibration shortcut.

Source snapshot fingerprints include the adapter version, relative inventory/rejections, content/sidecar/errata hashes, manifest identity, and filter/pair settings. Absolute roots live in private resolved config, not content identity. Relocating identical files permits equivalent scientific selection in a fresh run; existing run readback remains bound to its original resolved root/config. Do not silently relocate a completed run.

Before extraction verify selected file hashes; before compatible completed-workflow reuse revalidate the NIST preparation snapshot so changed root contents, manifest, errata, or selection cannot reuse stale results. Reinventory supported metadata/content rather than trusting modification times. The adapter declares `workflow_source_check` in private source provenance. NIST enables it for source-dependent main-workflow readback; FVC retains its established raw-independent completed-workflow readback. Both validate frozen metadata/manifest evidence before initial enrollment; changed selected image bytes are retained as per-slot extraction failures in the intended cohort rather than aborting all slots. Strict extraction resume validates the complete source snapshot and selected sources. Missing raw data blocks source-dependent resume; standalone link remains independent. Incompatible stage fingerprints require a new run. Publish extraction/output receipts atomically under guards using existing helpers; failed local unpack staging is cleaned, originals and previous outputs remain untouched.

## 8. Caching Strategy

AC-009, AC-022, AC-024: do not introduce an inventory cache based solely on filenames/mtime. Each fresh inspect verifies content; persisted inventory is immutable run evidence, not permission to ignore changed source. Cache only successful NBIS extraction under the existing source-hash/preprocessing/backend key. Selected publisher 500 DPI PNGs use the existing lossless conversion recipe. Any future transformation would require a new recipe fingerprint; it is outside this phase. Preserve existing strict enrollment/readback behavior and optional-backend failure semantics.

## 9. Performance & Scalability Posture

AC-006, AC-024: deterministic traversal stores metadata records but decodes and hashes supported images incrementally, with bounded workers and no full-release pixel array. Unsupported trees are classified from paths without decoding imagery. Keep exact batched NBIS scoring and existing matrix/output semantics; no ANN or benchmark target is added. Do not weaken image decompression limits to accommodate arbitrary inputs. Separate inventory/unpack, enrollment/cache hits, matching-only, and total attack timings; report hardware and effective threads. Use a manageable manifest cohort for genuine validation.

## 10. Failure Modes & Resilience

| Failure | Required outcome |
| --- | --- |
| Missing root/manifest or ZIP-only root | Actionable input/preparation error; no fetch or dataset fallback |
| Unsafe member/path/link or duplicate destination | Block extraction/preparation; publish no apparently valid output |
| Unsupported image pattern/category/DPI | Rejection/eligibility reason and counts; never guessed metadata |
| Conflicting checksum/identity or unverified errata correction | Row/directory diagnostics; block affected selection |
| No independent pair, absent requested finger/device, empty allocation | Preserve diagnostic inventory and fail before extraction |
| Source changes after freeze or during enrollment | Explicit failure/new-run instruction; no stale template success |
| Enrollment/scoring failure | Retain intended known/unknown membership and failure denominators; incomplete/nonzero under existing CLI policy |
| No calibration support | Blocked calibration report; never automatic fixed threshold or fabricated success |
| Completed output already exists | Strict compatible readback or new destination/run; never overwrite |

These outcomes cover AC-002, AC-003, AC-008, AC-011, AC-013, AC-014, AC-019, AC-022. Inspection may succeed with supported records plus ordinary rejections, but unsafe entries prevent preparation and scientific success. `allow_partial` affects existing explicit exit policy, not evidence of completeness.

## 11. Observability

AC-006, AC-023, AC-024: CLI returns actionable stage status and local artifact locations. Aggregate inventory distinguishes people, fingers, valid captures, duplicates, exclusions, and manifest scope. Frozen protocol records realized integer cohorts and mate prevalence. Reports retain original/scorable denominators, extraction/scoring failures, calibration unknown resolution, reject-all/fixed interpretation, and measured runtime. Distinct devices support a stated cross-device protocol only when actually selected; do not claim separate sessions, general interoperability, or population error guarantees. No hosted telemetry, feature flags, or new monitoring service.

## 12. Security & Privacy

AC-008, AC-020, AC-021, AC-027: reject symlink components, path escapes, special archive members, unsafe CSV references, and changed image content using existing guards plus NIST validation. Resource preflight protects inputs and requires workspace separation. Keep approved data and templates outside git; synthetic fixture names are invented and distinguishable from recorded source metadata. Honor NIST terms and Nail to Nail acknowledgment. Do not save expiring URLs or acquisition tokens in reports/config examples.

Retain allowlisted test exports only, with random opaque names and no raw/true IDs, paths, encounters, calibration rows, or truth. Audit hidden files and report projections. Standalone scorer consumes templates and compatible tools; no image or truth parameter is added. Isolated package validation uses only package/tools/output mounts, then private evaluation rejoins actual predictions afterward. Biometric templates remain restricted artifacts regardless of opaque naming.

## 13. Testing Strategy

### Automated fixtures and regression — AC-025, AC-027

Create synthetic documented-pattern fixtures for all accepted directories, FRGP mapping, filename/path disagreement, supplied segments versus composites, bit depth, known/unknown/conflicting DPI, publisher checksums, errata rules, duplicate representations/hashes, and unsafe links/paths. Generated image pixels are not fingerprint simulations. Test extraction budgets above/below 4 GiB by metadata fixtures and mocked streams without allocating giant data. Keep generic resource defaults and safe-extraction regressions.

Exercise manifest roundtrip/strict headers/JSON provenance, manifest-only base, root-plus-allowlist behavior, explicit pairs and unpaired fingers, corrected ambiguous metadata, forbidden category overrides, stale dimensions/hash assertions, relocated roots, and CLI/YAML/root-alias precedence. Verify inspection needs no NBIS and NIST never invokes public FVC fetch; block sockets in offline tests.

Use multiple fingers per synthetic person to test selection/group isolation; test 40-person allocation and tie cases independently, insufficient populations, fixed and unconstrained device choices, same-acquisition DPI variants, one-sided membership, private randomness, and schema dispatch. Keep existing FVC selection/readback/export outputs valid. Mutating only test scores/truth must not change calibration. Inject enrollment failures and verify original-known membership and exact denominators remain intact.

Audit aggregate outputs/plots and package contents for NIST identifiers, raw filenames, and paths. Test completed-run fingerprint rejection after changed source/manifest/errata, and unchanged compatible readback. Run repository lint, format, ty, offline pytest, build, and scientific/privacy review; record actual checks in the later execution record.

### Genuine approved-data validation — AC-021, AC-026, AC-027

Opt in with `FPLINK_RUN_INTEGRATION=1` plus caller-supplied `FPLINK_NIST_ROOT`, `FPLINK_NIST_ERRATA`, `FPLINK_NBIS_BIN_DIR`, and a workspace outside the inputs. Preparation/inspection is read-only against the extracted source; record source/archive hashes before and after. Use Linux CPU/container with networking disabled and record actual architecture/emulation/tool versions.

Precommit the integration selection rule before matching: right index, 500 DPI rolled, A=U, B=V, seed 733. After inventory validation, take the first 40 eligible people in a purpose-separated seeded metadata-only shuffle and write a local explicit-pair CSV manifest; use main mode and default fractions. This bounds enrollment to 64 slots and does not change product defaults. If fewer than 40 are eligible, record the blocker and require an explicitly documented new validation protocol before scoring; do not cherry-pick by extraction quality or matching results. Additional d-subset inventory proves parser coverage; synthetic tests cover its selection constraints. This protocol is a chosen baseline, not a claim that real integration has run.

Run complete enrollment/calibration/link/evaluate/report. Copy the finalized attack package into a separate container mounting only compatible tools/package/output, rerun linkage, and evaluate those actual predictions privately. Verify equality of decisions to the original standalone package run, coherent metrics, bound receipts, and unchanged intended cohorts; perfect accuracy is unnecessary. Keep real manifests/source IDs local. The repository execution record includes aggregate observed counts, portable commands, outcome/failure counts, timings, versions, and limitations. Any genuine blocker leaves AC-026 pending rather than marking it implemented.

### Design traceability

| Requirements | Acceptance criteria | Design / verification focus |
| --- | --- | --- |
| FR-001 | AC-001, AC-002, AC-003 | Sections 5, 7, 10, 13: portable inputs and safe local preparation |
| FR-002 | AC-004, AC-005, AC-006 | Sections 5, 9, 11, 13: documented inventory and exclusions |
| FR-003 | AC-007, AC-008, AC-009 | Sections 5–8, 12–13: canonical metadata and acquisition identity |
| FR-004 | AC-010, AC-011 | Sections 6, 10, 13: actual finger/device pairs |
| FR-005 | AC-012, AC-013 | Sections 6, 10, 13: validated CSV assertions and constraints |
| FR-006 | AC-014, AC-015, AC-016 | Sections 6, 13–14: deterministic person groups and versioning |
| FR-007 | AC-017, AC-018, AC-019 | Sections 4, 6–7, 10, 13: existing scientific stages and failures |
| FR-008 | AC-020, AC-021 | Sections 6, 12–13: projections and isolated linkage |
| FR-009 | AC-022, AC-023, AC-024 | Sections 7–11, 13: immutability, reporting, offline/bounded work |
| FR-010 | AC-025, AC-026, AC-027 | Sections 12–14: automated gates and genuine local evidence |
| FR-011 | AC-028, AC-029, AC-030, AC-031 | Section 5 dataset-agnostic contract: argument-only switch, adapter boundaries, shared workflow tests and review |

## 14. Backwards Compatibility

AC-016, AC-017, AC-022, AC-027: preserve FVC smoke mode, schema-1 protocol serialization, existing inventory behavior, immutable enrollment exports, attack schemas, score conventions, and original stage readback. Use explicit schema dispatch rather than new fields defaulting into legacy documents and changing their hashes. Generic extract limits remain unchanged unless the explicit caller supplies a higher expansion budget. NIST CLI examples use NBIS only; configuration support for DeepPrint is not production readiness. `--backend all` remains rejected for this phase's production workflow with an actionable Phase 6 limitation.

No feature flags or external issue tracker are introduced. The local work item carries design, plan, proofs, and implementation review. Native macOS, new GPU support, Colab, general interrupted-stage recovery, additional capture distributions, and resampling recipes remain separate work.

## 15. Risks & Mitigations

- Directory names alone cannot establish independent acquisitions: key impressions independently of DPI/representation, require documented evidence for novel layouts, and test duplicate representations.
- Errata could invalidate identity labels: preserve supplied evidence, conservatively exclude known ambiguous thumb cases, and never infer corrections from scores.
- Existing FVC assumptions span multiple modules: audit source scope, inventory summary, protocol readers, report strings/plots, and evaluation limitations with regression tests.
- Generic validators may under-check nested requirements: independently audit unique FR/AC IDs, statuses, proof anchors, and complete references in addition to required skill commands. Do not modify installed skills as part of this work item.
- Large data import could weaken resource guards: expose explicit bounded per-operation budgets and atomic fresh destinations; retain publisher archives and default limits.
- New source fingerprint checks may add readback I/O: accept metadata/hash verification cost for scientific correctness; standalone linkage still needs no sources.

## 16. Open Questions & Follow-ups

No unresolved product or architecture questions block planning. Implementation must validate full image readability and every selected file against supplied sidecars before locking real-data evidence; the two inspected checksum dialects are specified in section 5. Unexpected layouts or newly relevant errata remain explicit upstream blockers, not guessed rules. Real inventory and the predeclared 40-person U/V validation have completed; observed counts and limitations are in the execution record. The rule above was selected before matching results.

The delivery plan, implementation/review, ordinary gates, approved-data integration and criterion proofs are complete; see plan.md and execution.md. Support for non-500 DPI enrollment, repeated same-device captures outside documented b/d layouts, or additional distributions requires separately documented rules.

## 17. References

- [PRD](prd.md), [canonical requirements](requirements.yml), [roadmap](../../phases.md), and [specification](../../../../linkage.md).
- [Architecture](../../../../ARCHITECTURE.md), [design principles](../../../DESIGN.md), [core beliefs](../../../design-docs/core-beliefs.md), [stack](../../../STACK.md), [tooling](../../../TOOLING.md), [testing](../../../TESTING.md).
- [Operations](../../../OPERATIONS.md), [security](../../../SECURITY.md), [review](../../../CODEREVIEW.md), [local issue tracking](../../../ISSUE_TRACKING.md).
- [NIST TN 2007, section 5 and Table 6](https://nvlpubs.nist.gov/nistpubs/TechnicalNotes/NIST.TN.2007.pdf); publisher README/version/checksum files within approved local b/d archives and user-supplied errata, inspected read-only on 2026-10-22. No local source identifiers are reproduced here.
