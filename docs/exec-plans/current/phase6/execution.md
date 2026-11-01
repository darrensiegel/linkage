# Phase 6 Execution Record

Scope: execute all seven internal phases in plan.md sequentially.

## Implementation Blocks

- [x] Phase 1: backend contracts and compatible readers.
- [x] Phase 2: isolated production inference and strict templates.
- [x] Phase 3: immutable shared enrollment/cache.
- [x] Phase 4: exact scoring, calibration and standalone packages.
- [x] Phase 5: paired support and aggregate reports.
- [x] Phase 6: public workflow, ordinary checks and review.
- [x] Phase 7: genuine dual-dataset/backend and isolated linkage evidence.

## Test Blocks

- Preflight harness validation passed.
- Implementation and genuine checks recorded below.

## Work-Item Sync

Implementation changes and evidence are recorded here as gates pass. Completed Phase 5 criteria remain unchanged.

## Review Loop

Review follows passing implementation tests.

## Done Definition

All seven gates, repository checks, review, genuine integration and final requirement proof audit must pass before completion.

## Gates A–E: Contracts Through Comparison

Implemented registry-owned backend dispatch, strict legacy/new schema readers, validated runtime controls, isolated schema-2 enrollment jobs, bounded CPU inference, schema-2 neural extraction results/manifests, and schema-3 neural exports/finalized packages. Numeric templates preserve two normalized branches and unrenormalized 512-component concatenation; exact scoring imports NumPy only. Successful neural cache entries bind source, geometry, encoder, preprocessing, worker/lock and environment evidence. Backend-specific markers/publication preserve frozen protocol/config/identities when adding a backend.

Shared calibration, finalization, linkage, evaluation and reporting select backend-aware artifacts; original NBIS readers/writers remain supported. Comparison binds both analyses to one prepared run, intersects enrolled gallery/probes, excludes unavailable known mates without relabeling, excludes failed paired rows symmetrically and applies unchanged calibration policies. Original and paired aggregate outcomes are reported together.

Focused verification: 29 tests passed across `test_deepprint_production.py` and `test_dataset_workflow.py` before the final schema refinements. These include both dataset adapters through the public all-backend CLI, backend addition/readback, cache reuse, corrupt numeric templates, worker crashes/malformed mapping and hand-counted missing-mate/scoring exclusions. Earlier full offline regression: 242 passed, five genuine integration tests deselected. Final suite/build/review and genuine evidence remain pending.

## Design Reconciliation

Preserve existing positional enrollment tuple internally rather than introducing an unnecessary breaking named-view migration; schema-dispatched manifests provide the required backend distinction. Shared `TemplateScorer` protocol documents the matching boundary. Production neural extraction owns batch/cache traversal, while NBIS retains the existing per-slot cache implementation. Both return per-slot outcomes to shared publication.

Exact neural scoring uses gallery blocks with consistent float32 elementwise product/sum reduction per pair, independent of configured block size. This bounds array memory and avoids threshold decisions changing with a BLAS block kernel. Current downstream search still materializes score CSVs as before; it is not a streaming search engine or an all-release scalability claim. Comparison seals private support/outcomes and aggregate metrics/report, reusing source matrices rather than duplicating paired CSVs.

## Gate F: Public Workflow and Ordinary Checks

`run --backend all` and staged backend selection are wired to shared services; new `compare` binds existing analyses. Both dataset configurations exercise identical public CLI calls. New versioned workflows preserve old workflow.json and legacy NBIS defaults.

Linux x86-64 Docker emulation, Python 3.11.17/uv 0.13.1, network disabled:

- `UV_PROJECT_ENVIRONMENT=/opt/fplink uv sync --locked --group dev --offline`: passed.
- Ruff lint and formatting: passed; ty: passed.
- `uv run pytest -q -m "not integration"`: 253 passed, five integration tests deselected before the new Phase 6 opt-in cases were added.
- `uv build --offline`: wheel and sdist passed.
- Harness-review delegated read-only review is in progress, as required by its skill. Initial observations about missing aggregate neural timing projection and calibration receipt validation were fixed; follow-up review and regression checks remain pending.

Prepared validation-only configurations under ignored work/phase6 using existing genuinely verified resources as explicit external catalog entries. Source/checkpoint assets and original catalogs were not modified. The NIST manifest declares the pre-existing metadata-only 40-person U/V right-index rolled 500 DPI protocol; no cohort selection uses Phase 6 matching outcomes. Original approved inputs are read-only.

## Review Loop: Resolved Findings

Harness-review delegated read-only review found four P2 issues: absent workflow calibration receipt comparison, missing aggregate neural load/inference timing projection, ignored explicit multi-workflow analysis selector, and missing original/paired coverage/device context in comparison Markdown. All were fixed; follow-up review confirmed the fixes. Link timing metadata now records block size and actual CPU device too.

Follow-up numeric review found that loading NPY before validating declared shape could attempt excessive allocation. Validation now parses a bounded literal header first, requires exact float32 `(512,)` geometry/C order, and reads exactly 2048 payload bytes before allocation. A small file declaring an enormous shape is rejected without calling NumPy's loader. Focused tests passed (22 neural-production tests, including fingerprint invalidation and malformed worker outcomes); final consolidated checks follow documentation reconciliation.

## Gate G: Genuine Production Evidence

Executed `FPLINK_RUN_INTEGRATION=1` with `FPLINK_PHASE6_FVC_CONFIG` / `FPLINK_PHASE6_NIST_CONFIG` pointing to explicit local YAML inputs, using `pytest -q -s tests/test_phase6_integration.py -k fvc` and `-k nist` in the network-disabled Linux x86-64 container. Each case passed, including complete production workflows, common-support comparisons, source checks and strict completed-workflow readback. FVC took 23.87 s; NIST took 57.08 s on the emulated validation route. These wall times are not native performance benchmarks.

Both backend enrollments succeeded on all 16 FVC slots and all 64 NIST slots. NIST is the metadata-declared 40-person U/V right-index rolled 500 DPI protocol (calibration 12 people, test 28); FVC remains a tiny finger-level smoke test. Calibration unknown resolution is 100 percentage points for FVC and 50 for NIST. Zero empirical calibration FPIR does not establish a population 1% guarantee.

| Dataset/backend | Sealed threshold | Test correct known acceptance | Wrong known acceptance | Known rejection | Unknown acceptance |
| --- | --- | --- | --- | --- | --- |
| FVC / NBIS | 39 | 4/4 | 0/4 | 0/4 | 0/1 |
| FVC / DeepPrint | 1.6351172924041748 | 0/4 | 1/4 | 3/4 | 1/1 |
| NIST / NBIS | 58 | 11/17 | 0/17 | 6/17 | 0/5 |
| NIST / DeepPrint | 1.9518998861312866 | 0/17 | 1/17 | 16/17 | 0/5 |

No extraction/scoring failures occurred. Common-successful support equals original support here: FVC gallery/probes 5/5, NIST 23/22, with no exclusions. Synthetic tests separately cover unequal coverage and missing mates. Each threshold was fit only on its own calibration population before opening the test export. Poor neural outcomes were retained rather than tuning test thresholds or selecting a more favorable cohort.

Investigated encoder integrity by running the new production worker on the exact two genuine inputs from retained Phase 2 feasibility evidence, using batch size 3 (a real short final batch). Both 512-component vectors match byte-for-byte (maximum component difference 0.0), combined norms approximately sqrt(2), and raw dot score exactly 1.1251473426818848. This confirms preservation of the previously verified upstream inference convention; it does not validate scientific accuracy on these datasets or explain away weak generalization.

Fresh neural enrollment: FVC model load 0.929 s / inference 6.145 s / enrollment wall 14.680 s; NIST model load 0.854 s / inference 24.955 s / enrollment wall 33.452 s. Batch size 8, four CPU threads, no neural cache hits. Original neural attack wall times 0.0185 s (25 comparisons) / 0.1515 s (506); NBIS 0.3554 s / 4.8527 s. These small emulated workloads include loading/search in attack wall time; differing quality prevents a claim of equivalent-error speed superiority. Actual neural templates are 2176 bytes each, including NPY header.

Local evidence remains under ignored work/phase6, with source inputs outside generated outputs. Runtime resources, source/checkpoint pin, worker lock/environment, platform, frozen IDs/protocol and sealed analysis identities are bound in private artifacts. No biometric images/templates or participant IDs are included in this record.

## Installed-Wheel Isolation and Source Preservation

Built `fplink-phase6:wheel` from the final wheel in a minimal wheel-only build context; its package imports from site-packages. A separate `--network none` container mounts only copied finalized packages read-only, copied NBIS binaries read-only and output writable. It has no mounted source/raw/private/checkpoint/encoder environment, and `torch` is absent. Used `link --score-block-size 3 --offline` for four packages.

Both NBIS and DeepPrint reproduced all 25 FVC scores / five predictions and all 506 NIST scores / 22 predictions exactly. Actual isolated predictions were evaluated and reported privately afterward in separate versioned analysis copies, preserving original comparison bindings. All four private evaluations/reports completed. Source hash checks verified all 80 inventory captures unchanged for each input (NIST manifest scope), beyond only the enrolled slots. Original NIST extraction was read-only; no restricted acquisition or source transformation occurred.

Local verification: `work/phase6-isolation/verification.json`; encoder parity: `work/phase6/upstream-parity/parity.json`. These paths are evidence locations, not application defaults. Generated biometric assets and private manifests remain ignored.

Review follow-up confirmed all five issues resolved, including bounded header parsing, with no remaining blockers identified. Native macOS, GPU/MPS and other neural architectures remain unverified. No population accuracy, equivalent-error speed advantage or independent replication claim follows from these small/emulated experiments.

## Final Verification and Closure

Final locked offline setup, Ruff lint, Ruff format check, ty, 257 ordinary offline tests (seven integration cases deselected), and wheel/sdist build passed. Genuine Phase 6 FVC and NIST integration each passed separately, as did copied-package score/prediction parity and private evaluation. Historical completed Phase 5 FVC and NIST workflow readback also passed with their original mounts and configuration, without rewriting artifacts.

All seven plan gates and 22 acceptance criteria are complete with design/plan/code/test/execution proofs. Source-specific dataset rules remain adapter-owned; shared workflow switching is configuration-only. Follow-up review found no remaining blockers. No broader native/accelerator/recovery support is claimed.

The installed requirements verifier assumes a Git root and otherwise scans to filesystem root. Because this workspace has no .git, implementation verification uses a bounded temporary mirror containing only source, tests and this work item, with a root marker for that verifier. This does not create repository Git history or commit provenance. Independent auditing checks every nested criterion, status, proof path/anchor and requirement reference against the actual repository.

## Subsequent Preprocessing Erratum

The later [DeepPrint preprocessing investigation](../deepprint-preprocessing/execution.md) confirmed that this phase's grayscale-only worker omitted the pinned upstream dataset evaluation binarizer. Earlier vector parity established consistency with the prior wrapper, not parity with complete upstream preprocessing. The measured numbers above remain the preserved grayscale-only baseline; they must not be presented as performance of the complete upstream recipe. The separate investigation adds full-path parity, explicit recipe controls and unused-person validation without overwriting these artifacts.
