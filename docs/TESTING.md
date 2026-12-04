# Testing

## Test Types

Use pytest for offline unit/adapter tests; Hypothesis for partition and numeric invariants. Use pytest-cov to locate untested scientific branches, rather than imposing an arbitrary percentage.

Prioritize person-disjoint splits, distinct A/B captures and hashes, dataset-qualified IDs, attack/truth separation, and linker execution with only the attack directory. Hand-built score matrices cover ties, rejection, score direction, gallery-max calibration, FPIR, failures, and undefined denominators. Test safe extraction, offline behavior, cache invalidation, and NBIS batch/single-pair agreement.

Register an opt-in `integration` marker for real FVC/backend runs; ordinary tests must need neither network nor biometric assets. Use synthetic metadata and numeric fixtures; do not commit NIST templates or images.

Shell/resource tests cover config, workspace preservation, transfer/extraction safety, catalog validation, overrides, stale evidence, failure isolation, and read-only doctor. All 231 current offline tests pass on Linux x86-64 (emulated), Python 3.11.17; network connections are blocked. Phase 4 coverage was 85%, excluding actual separate-worker execution; overall coverage was not remeasured in Phase 5. Phase 1's 88 tests previously passed on ARM64 too.

Four opt-in genuine integration checks cover both backend feasibility cases, Phase 3 enrollment/scoring, and Phase 4 complete NBIS/FVC execution. Run with networking disabled and explicit retained resources. Separate installed-wheel linkage mounts only copied package/tools/output; its 25 scores and five predictions match the original and are evaluated privately afterward. See the [Phase 4 record](exec-plans/current/phase4/execution.md). Synthetic tests cover hand-counted calibration/metrics, missing mates, failures, provenance/readback, privacy, and headless reporting. Integration requires `FPLINK_RUN_INTEGRATION=1`; ordinary tests block networking.

## Required Gates

Follow [tooling](TOOLING.md). Before claiming a backend works, record one real FVC end-to-end run and actual hardware/resources. NIST fixtures can validate parsers while real-data integration remains explicitly pending. Perfect matching is not an acceptance criterion.


## Phase 5 dataset contracts

Shared CLI/Python workflow tests run FVC and NIST configurations through identical public services. Synthetic non-biometric PNG fixtures cover documented SD302 parsing, both checksum dialects, acquisition/DPI variants, CSV assertions, device rules, conservative thumb errata, path/link guards, private errata copies, manifest scope, and sidecar-only snapshot invalidation. Main-mode tests verify deterministic 40-person allocation and multi-finger person separation. Failed-mate tests preserve intended membership on both inputs.

Opt-in `tests/test_phase5_integration.py` requires `FPLINK_RUN_INTEGRATION=1`, `FPLINK_NIST_ROOT`, `FPLINK_NIST_ERRATA`, `FPLINK_NBIS_BIN_DIR`, and `FPLINK_NIST_WORK_DIR`. It inventories actual approved b/d data and freezes a metadata-only 40-person U/V right-index 500 DPI cohort before scoring. Real data and generated manifests remain local. Genuine CLI runs also differ only by configuration argument; copied installed-wheel packages match all scores/predictions in network-disabled containers without raw/private mounts. See the Phase 5 execution record for final counts, commands and limitations.

## Phase 6 backend contracts

`test_deepprint_production.py` covers strict bounded NPY parsing, finite/branch norms, raw dot scoring, block invariance, malformed/crashed workers, immutable backend addition, successful cache reuse and encoder/environment invalidation. `test_dataset_workflow.py` runs the same public all-backend CLI and compatible readback over both adapters. Hand-counted comparison tests retain failed-mate and scoring exclusions.

Opt-in `tests/test_phase6_integration.py` uses `FPLINK_RUN_INTEGRATION=1` and caller-supplied `FPLINK_PHASE6_FVC_CONFIG` / `FPLINK_PHASE6_NIST_CONFIG`. Both genuine cases passed on Linux x86-64 CPU under emulation, with complete enrollment and weak neural test outcomes retained. Separate installed-wheel linkage exposes only copied finalized packages, NBIS tools and output; no raw/private/encoder assets or torch. Exact predictions/scores are checked and then privately evaluated. See the Phase 6 execution record for counts, limitations and final gate results.

The preprocessing investigation adds offline geometry/branch/policy/lifecycle tests. To verify retained genuine evidence without reopening the final cohort, set `FPLINK_RUN_INTEGRATION=1` and `FPLINK_PREPROCESSING_STUDY_DIR` to the private completed study directory, then run `pytest tests/test_preprocessing_integration.py`. See its execution record for scientific limits.

Section 3.9 tests in `test_protection.py` cover branch-wise orthogonality and weighted score preservation, inverse recovery, weighted/unweighted end-to-end CLI execution, baseline immutability, copied-package standalone linkage, strict replay and tamper/duplicate rejection. The [extension record](exec-plans/current/linkage-protection/execution.md) documents genuine retained NIST/FVC postprocessing and isolated installed-wheel equivalence. Numeric fixtures are contract evidence only.

The IoM contracts in `test_iom.py` verify known argmax indices, equal branch weighting, index bounds, direct encoding of original development and test embeddings, split separation, isolated relinking and sealed readback. See the [IoM execution record](exec-plans/current/deepprint-iom/execution.md) for retained-template evidence.
