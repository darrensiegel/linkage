# Phase 5 Execution Record

Work item: `docs/exec-plans/current/phase5`. All seven internal phases were implemented sequentially. Preflight work-item validation passed. Dataset-specific input rules stay in adapters; both datasets use the same downstream pipeline and public commands.

## Scope from plan.md

Canonical adapters/FVC compatibility → safe local SD302 inventory → manifest pairs → generic main allocation → shared workflow/integrity/reporting → argument-only switching/checks → genuine dual-dataset and isolated-link evidence.

## Implementation Blocks

- [x] Gate A: canonical `PreparedDataset`/pair/context boundary, one adapter dispatch, preserved FVC smoke selection and legacy readback.
- [x] Gate B: explicit atomic `unpack-local`, caller-bounded expansion, documented b/d parsing, image/DPI/checksum validation, notices and errata evidence.
- [x] Gate C: strict CSV assertions/pairs, row diagnostics, known-device and provenance guards, independent acquisitions and deterministic device rules.
- [x] Gate D: generic Hamilton allocation, person separation, private record randomness, schema-2 `group-main-v1`, unchanged schema-1 interpretation.
- [x] Gate E: shared stages, frozen aggregate context, source/manifest/sidecar snapshots, failed-mate denominators and private export boundaries.
- [x] Gate F: public CLI/Python switching contracts, portable configs/docs, ordinary verification and scientific/privacy review.
- [x] Gate G: genuine NBIS/FVC and approved NBIS/NIST runs, installed-wheel isolation, private evaluation, source immutability checks.

## Test Blocks

| Check | Observed result |
| --- | --- |
| Existing baseline | 200 offline tests passed before NIST integration |
| Locked environment, Ruff lint/format, ty | Passed on Linux x86-64 |
| Final offline tests | 231 passed; five opt-in integration cases deselected |
| Wheel and sdist | Built successfully |
| Genuine NIST test | `tests/test_phase5_integration.py`: one passed, networking disabled |
| Genuine public CLI | Both datasets complete with the same command, changing only configuration argument |
| Installed-wheel isolation | NIST: 506/506 scores, 22/22 predictions identical; FVC: 25/25 scores, 5/5 predictions identical |
| Private evaluation of isolated predictions | Complete for both; reports generated and public artifact privacy audited |
| Source protection | Archives matched supplied hashes before/after unpack; final dataset snapshots and 64 NIST/16 FVC selected slots unchanged |

Python 3.11.17, uv 0.13.1, NBIS 5.0.0; `python:3.11-bookworm`, Linux x86-64 under Docker emulation on an ARM64 host, four workers, CPU. Native macOS, GPU/MPS and Colab remain unverified. Neural dependencies were not added. No host-global installs or source dataset edits.

Commands executed in the locked Linux environment:

```bash
uv sync --locked --group dev --offline
uv run ruff check .
uv run ruff format --check .
uv run ty check
uv run pytest -q -m "not integration"
uv build --offline
```

The environment variable `UV_PROJECT_ENVIRONMENT=/opt/fplink` selected the container-local environment. Docker networking was disconnected before definitive checks. Ordinary tests block sockets and use invented metadata/non-biometric images. The preinstalled uv wheel was obtained from PyPI after the initial pip setup stalled; no application dependency or lock change was needed.

### Genuine Approved NIST Evidence

Approved b/d archives were explicitly unpacked into a separate caller-selected sibling directory with expected SHA-256 checks and read-only archive mounts. The b operation used an 8 GiB expansion budget; d used 1 GiB. Source archives were preserved; import receipts hold archive and derived-tree hashes. No whole-release unpacking or restricted download was introduced.

Real local inventory: **16,061 supported captures, 200 known people, 2,000 physical fingers**. DPI distribution: 11,141 at 500 DPI and 4,920 at 1000 DPI. Device counts: U/V 4,000 each; R 1,840; S 1,080; K 930; L 1,953; M 1,979; P 279. **876 original slap composites were rejected**. These are observed local counts, not hardcoded release requirements. Publisher sidecars validated the supported images; 1000 DPI images were not enrolled.

Predeclared protocol: right index, rolled, 500 DPI, U→V, seed 733; select 40 eligible people using metadata-only `integration-cohort` shuffle, then write a local explicit-pair CSV before extraction. Calibration: 12 people (7 overlap, 3 A-only, 2 B-only); test: 28 (17/6/5). All **64/64** intended enrollments succeeded. Calibration gallery/probes: 10/9; test gallery/probes: 23/22. People and acquisitions remain separated as specified.

- Calibration threshold: **58**, 7/7 known correct accepted, 0/2 unknown accepted. Empirical unknown FPIR resolution is **50 percentage points**, not evidence of 1% population performance.
- Test: **11/17 correct accepted**, **6/17 rejected**, **0/17 wrong accepted**, **0/5 unknown accepted**. Rank-1 17/17; accepted precision 11/11; no unavailable enrollments or failed comparisons.
- Initial enrollment wall time: approximately 4.81 s, no cache hits. Test matching wall window: approximately 4.42 s; total attack: 4.60 s; summed concurrent matcher durations: 15.44 s. Test template bytes: 128,056. These emulated small-cohort measurements are not comparative performance claims; inventory/import/setup are separate.

Genuine opt-in command, with caller-supplied paths:

```bash
FPLINK_RUN_INTEGRATION=1 FPLINK_NIST_ROOT="$SD302_EXTRACTED" \
FPLINK_NIST_ERRATA="$SD302_ERRATA" FPLINK_NBIS_BIN_DIR="$NBIS_BIN" \
FPLINK_NIST_WORK_DIR="$NIST_WORK" \
uv run pytest -q -s tests/test_phase5_integration.py
```

The test passed in approximately 183 s including repeated source inventory/verification. Initial run: `work/phase5-nist/runs/f047d645245145a79ac82c9f321f0fed`; local summary: `work/phase5-nist/phase5-evidence.json`. Exact real selection/configuration and source metadata remain in ignored local artifacts.

### Genuine FVC and Argument-Only Switching

FVC used the same NBIS CPU orchestrator with its original 4/6-finger smoke protocol. All **16/16** enrollments succeeded. Threshold **39**; test 4/4 known correct accepted, 0 wrong/rejected, 0/1 unknown accepted; rank-1 4/4. Its single calibration unknown gives **100-percentage-point** empirical resolution. These remain exploratory finger-level results, not person-level evidence.

Fresh public CLI validation mounted NIST archives/extracted data, FVC data and NBIS binaries read-only in a network-disabled container. Both commands completed:

```bash
fplink run --backend nbis --config "$FVC_CONFIG"
fplink run --backend nbis --config "$NIST_CONFIG"
```

The configurations supplied their respective input roots, protocols and a workspace outside the source roots. Both invoked prepare → enrollment → calibration → link → evaluation → report. Source images were not rewritten. NIST's repeat reused all successful extraction cache entries; it is not another independent sample or an extraction benchmark.

- FVC CLI run: `work/phase5-fvc/runs/5c2527136e524dc4b1c5f07c7024e993`; summary `work/phase5-fvc-cli.json`.
- NIST CLI run: `work/phase5-nist/runs/59a43f5ac6394ffda890f8ff8869433a`; summary `work/phase5-nist-cli.json`.
- Final before/after source snapshot/slot audit: `work/phase5-source-check.json`.

### Independent Installed-Wheel Linkage

Installed the built wheel without dependencies/network into the retained Linux runtime and confirmed imports came from installed `site-packages`, not editable repository source. Separate `--network none` containers mounted only copied finalized packages at `/attack:ro`, exact compatible NBIS tools at `/nbis:ro`, and fresh output directories at `/output`. No repository, raw/extracted data, private truth, calibration, or run mounts were present.

```bash
python -I -B -c 'from fplink.cli import app; app()' link \
  --attack-dir /attack --output /output/result --nbis-bin-dir /nbis --offline
```

All actual ordered scores and predictions matched the original package runs exactly: **506 scores/22 probes for NIST**, **25 scores/5 probes for FVC**. Actual isolated predictions were then evaluated/reported in the private normal environment. Audit confirmed aggregate reports and package metadata omit source roots, filenames, physical-finger IDs and person IDs. Templates remain restricted biometric artifacts.

Local evidence: `work/phase5-isolation/{nist,fvc}/private-verification.json` plus copied packages/results. Original FVC isolated run was `work/phase5-fvc/runs/ce57766a37bb45d2b14d0e5bb2ee18d4`; original NIST isolated run is the opt-in run above. Later CLI runs use independent opaque IDs and are repetitions of the same scientific selection, not independent replication.

## Work-Item Sync

- New protocol version is dataset-neutral `group-main-v1`; FDD/plan updated accordingly. Source-specific eligibility remains in dataset modules; main allocation and scientific stages contain no FVC/NIST name branches. The only shared protocol dataset name is the preserved legacy schema-1 selection-version literal.
- Resolved `dataset.inventory_scope` explicitly preserves root versus manifest-only inventory behavior. Reports separate full inventory, manifest candidates and actual frozen enrollment distributions.
- Private source provenance records adapter lifecycle capability `workflow_source_check`. NIST main workflow readback checks the source snapshot; FVC keeps its established raw-independent completed-workflow readback. Initial enrollment validates metadata/manifest and records changed images as failed slots; strict extraction resume checks the complete snapshot. This preserves existing failure and readback contracts.
- Explicit expanded-archive budgets keep the generic 4 GiB default. Real b preflight exposed an existing quadratic conflict scan; a strict-parent index now provides equivalent conflict detection with bounded per-entry work. Safety regression tests and review passed.
- README, configuration, repository guide, architecture, backend/frontend/testing and plan status now describe the shared workflow. DeepPrint production, additional distributions/resampling and Colab remain later phases.

## Review Loop

Delegated harness-review rounds followed passing tests, as required by the review skill. Findings fixed:

1. P2: inventory and selected populations conflated. Added scope/manifest counts and frozen-slot distributions; regression verifies 160 inventoried/80 manifest candidates/64 actual slots on synthetic data.
2. P2: manifest-scoped sidecar hashes and private errata content missing. Bind consulted sidecars regardless of scope, copy supplied errata privately with hash checks, and test sidecar-only mutation invalidation.
3. P2: a rejected checksum symlink could still be followed while hashing notices. Guard metadata hashes with `checked_path`; regression asserts rejected links are never hashed.

Subsequent review found no missed extraction path conflicts in the parent-index optimization and no blocking defect in final source-check/failure-accounting changes. Additional primary review tightened manifest device/provenance/encounter assertions, with negative tests. All findings were resolved; final ordinary checks were rerun. Real integration and isolation are actual evidence, not substitutes for test doubles.

## Done Definition

- [x] Seven internal phases and gates complete, with required review fixes.
- [x] Ordinary checks, genuine dual-dataset runs, isolation and source checks passed.
- [x] PRD/FDD/plan and canonical proofs match implemented behavior.
- [x] Work-item/requirements validation and independent nested proof audit passed.

The workspace has no `.git`. Requirements implementation scanning therefore uses a bounded temporary mirror of source/tests/work-item docs with a marker `.git`, plus an independent nested status/reference/proof audit. No repository initialization, root filesystem scan, commit, or push is performed. NIST approval does not authorize external redistribution; no biometric assets or source metadata were added as repository fixtures.


## Documentation Reconciliation After Implementation

Reanalysis compared the Phase 5 PRD and `linkage.md` with current adapter/CLI/stage/scoring/cache code, the roadmap, and Phase 1–5 records. Corrected superseded production-backend examples, flat artifact paths, seeded opaque IDs, failure-cache wording, NIST preparation/DPI/manifest scope, and resume/recovery claims. Kept DeepPrint production/comparison, broader handoff, and Colab as later roadmap work. NBIS currently uses bounded per-pair BOZORTH3 processes, not implemented gallery/list batching. All existing 11 FR / 31 verified AC and historical proofs are preserved; no application behavior or new research result is introduced. This pass validates documentation and canonical requirement integrity only, without rerunning implementation/integration tests.
