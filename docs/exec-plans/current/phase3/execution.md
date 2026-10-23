# Phase 3 Execution Record

Work item: `docs/exec-plans/current/phase3`; all six internal phases completed sequentially.

## Scope from plan.md

Canonical FVC inventory → frozen cohorts/private intent → reusable NBIS extraction/cache → failure-aware enrollment/test export → template-only scoring → real integration, review, and handoff. Calibration/linkage/evaluation/reporting remain deferred.

## Implementation Blocks

- [x] Gate A: typed capture metadata/nulls, deterministic inventory/CSV, rejection/missing diagnostics, safe source resolution, and operational `datasets inspect`.
- [x] Gate B: seeded finger-disjoint cohorts/capture choices, private fictional bindings, immutable protocol/intent/truth, and operational `prepare`.
- [x] Gate C: genuine `NbisBackend` fingerprint/extract contracts, shared XYT validation, lossless route, and success-only validated cache.
- [x] Gate D: all-slot enrollment, private calibration/results/failures/timings, allowlisted copied test export, immutable publication and strict resume.
- [x] Gate E: genuine template-only BOZORTH3 score matrices with ordered IDs, empty/failure states, independent pair parity, and isolated scoring.
- [x] Gate F: real integration, CLI walkthrough, compatibility/package checks, review fixes, docs, and canonical requirement proofs.

## Test Blocks

| Check | Actual result |
| --- | --- |
| Preflight work-item validation | Passed before implementation |
| Locked uv sync; Ruff lint/format; ty | Passed |
| Offline pytest | 168 passed; 3 integration cases deselected |
| Offline pytest-cov | 84% overall; separate neural worker not measured; no percentage gate |
| Wheel/sdist build and clean-wheel installation | Passed; console version/config and new modules work outside source |
| Network-disabled opt-in integration | 3 passed: NBIS/DeepPrint Phase 2 feasibility plus Phase 3 enrollment/scoring |
| Genuine CLI inspection/preparation/extraction/resume | Passed with networking disabled |
| Isolated copied-export scoring | 5×5 complete; all 25 cells match independent BOZORTH3 calls; no raw/private/repository mount |
| Review and final work-item/requirements checks | Passed; explicit nested audit supplements installed scripts |

Python 3.11.17/uv 0.13.1 in `python:3.11-bookworm`, Linux x86-64 under Docker emulation on an ARM64 host. No global host installs, new runtime dependencies, or source-data changes. Native macOS/GPU/Colab remain unverified. NBIS previously passed native Linux ARM64 feasibility; Phase 3 enrollment was tested on emulated x86-64 CPU.

### Genuine Evidence

Retained Phase 2 publisher assets and genuine NBIS build were reused. An early direct extraction of FVC 101_1 produced 33 minutiae under `work/phase3-probes/`. Initial integration extracted all selected captures; later runs reused the validated source/backend-keyed cache, rechecking source content. No synthetic templates entered real integration.

Default inventory: 80 captures, 10 fingers, eight impressions each, no rejection/missing captures. Default protocol: 4 calibration fingers (2 overlap/1 A-only/1 B-only), 6 test fingers (4/1/1); A/B sizes 3/3 and 5/5. All 16 intended enrollments succeeded, zero failures. Current cached templates total 10,994 bytes; timings distinguish cache reuse from extraction and are not a throughput benchmark.

- Final integration run: `work/phase2-x86/runs/64f21a48433f48f59342975bc2d532b6`.
- Integration summary: `work/phase2-x86/phase3-evidence.json`; matrix: `work/phase2-x86/phase3-scores/ea364f4084334214a601cf14ca3d8e47/scores.csv`.
- Actual CLI run: `work/phase2-x86/runs/f2e2bf5921c94f99a56a326745c72cee`; commands/results: `work/phase3-cli-evidence.json`.
- Independent isolation results: `work/phase3-isolation/scores.csv`, companion result JSON, and `environment.json`. Only the installed wheel environment, copied attack package, NBIS tools, and output directory were mounted; Docker networking was disabled.

These local ignored artifacts include protocol/input/backend hashes, recorded version checks, commands, private diagnostics, coverage, and template hashes. Container paths use `/workspace`; reuse mount locations rather than relocating installed environments. Exports are biometric artifacts and remain explicitly uncalibrated (`threshold: null`), with no predictions, thresholds, accuracy, person-level, or NIST claims.

Verified CLI sequence inside the Python/uv container:

```bash
uv run fplink datasets inspect --work-dir work/phase2-x86 --device cpu --offline
uv run fplink prepare --config configs/fvc-smoke.yaml --work-dir work/phase2-x86 --device cpu --offline
uv run fplink extract --run-dir work/phase2-x86/runs/RUN
uv run fplink extract --run-dir work/phase2-x86/runs/RUN --resume --offline
```

Opt-in integration: `FPLINK_RUN_INTEGRATION=1 FPLINK_INTEGRATION_BACKEND=all FPLINK_INTEGRATION_OFFLINE=1 FPLINK_INTEGRATION_WORK_DIR=/workspace/work/phase2-x86 uv run pytest -m integration -q`, run in Docker with `--network none`. `RUN` above is the actual CLI run recorded in the summary. Ordinary tests block networking and use synthetic fixtures with distinct source hashes.

## Work-Item Sync

PRD/FDD/plan and README/context docs now describe implemented behavior. Security review required private randomness for opaque IDs, names, and export order: the public seed reproduces scientific cohorts/capture choices, while persisted private bindings support exact readback. This prevents reconstructing links from generation order. A new run intentionally has unrelated opaque bindings.

Exports add template-output hashes for copy integrity, never source hashes. Scoring exposes optional bounded workers. Some planned test files are consolidated into inventory/backend tests. Genuine TIFFs lack physical-resolution tags; Pillow's synthetic 1-DPI fallback is ignored, while conflicting actual physical tags are rejected against documented 500 DPI. No batch flags were invented.

## Review Loop

Delegated review identified and verified fixes for public-seed pairing leakage, cache ancestor symlink writes, source mutation during extraction, hidden export sidecars, and enrollment publication-state checks outside the writer guard. Each has a focused regression. Final reviewer confirmation: no remaining blocking source findings. Tests/integration were executed by the primary agent; the reviewer did not independently rerun them.

## Done Definition

- [x] All six phase tasks and gates complete.
- [x] Synthetic and genuine checks pass; coverage and platform limits recorded honestly.
- [x] Review resolved; docs and all 8 FR / 26 AC proofs synchronized.
- [x] Final requirements/work-item validation passes.

Handoff: Phase 4 adds calibration, standalone linkage decisions, evaluation, reports, and complete run orchestration. NIST, DeepPrint production enrollment, generalized resume, and Colab remain later roadmap work.
