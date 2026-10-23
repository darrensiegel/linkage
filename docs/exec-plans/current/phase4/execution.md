# Phase 4 Execution Record

All six internal phases completed sequentially. Preflight validation passed.

## Scope from plan.md

Shared search/integrity → calibration/finalization → standalone linkage → private evaluation → aggregate reports → complete experiment and isolation.

## Implementation Blocks

- Gate A: pure ordered search, stable ties, threshold/reject-all policies, exact stage seals and raw-independent enrollment readback.
- Gate B: restricted calibration-only gallery-max fitting/support, explicit fixed sensitivity, separate schema-2 package; original enrollment/schema-1 exports unchanged.
- Gate C: package/tools-only linker, real BOZORTH3 scores/predictions, failures and separate matching-wall/process timing.
- Gate D: private truth joins, original known/unknown cohorts, missing-mate accounting, explicit count/denominator/null metrics and descriptive sweeps.
- Gate E: aggregate Markdown/two headless plots, support/coverage before performance, no private per-record attachments.
- Gate F: full CLI/services, bound workflow readback, genuine integration, copied-package isolation, review and documentation.

## Test Blocks

| Check | Result |
| --- | --- |
| Locked uv sync; Ruff lint/format; ty | Passed |
| Offline pytest | 200 passed; four integration cases deselected |
| Coverage | 85% overall; separate neural worker unmeasured; no percentage gate |
| Wheel/sdist and isolated wheel install | Passed |
| Network-disabled genuine integration | Four passed: both backend feasibility checks, enrollment/scoring, complete NBIS experiment |
| Full CLI and all stage readbacks | Passed |
| Clean-wheel isolated link | 25/25 scores and 5/5 predictions identical; actual isolated results evaluated/reported privately |
| Harness checks and nested requirements audit | Passed; all 8 FR / 27 AC verified |

Python 3.11.17/uv 0.13.1, `python:3.11-bookworm`, Linux x86-64 under Docker emulation on an ARM64 host. Matplotlib 3.11.2 renders with Agg; NumPy is transitive. Native macOS/GPU/Colab remain unverified. No host-global installs or source-data changes.

Required checks: `uv sync --locked --group dev`, `uv run ruff check .`, `uv run ruff format --check .`, `uv run ty check`, `uv run pytest -m "not integration"`, and `uv build`. Coverage additionally used `--cov=fplink --cov-report=json:work/phase4-coverage.json`.

Genuine integration ran with Docker networking disconnected:

```bash
FPLINK_RUN_INTEGRATION=1 FPLINK_INTEGRATION_BACKEND=all \
FPLINK_INTEGRATION_OFFLINE=1 FPLINK_INTEGRATION_WORK_DIR=/workspace/work/phase2-x86 \
uv run pytest -m integration -q
```

### Genuine Evidence

Retained publisher FVC assets/NBIS 5.0.0 build were reused; no synthetic templates entered integration. Default protocol has 80 inventory captures, 4 calibration fingers and 6 test fingers; all 16 intended enrollments succeeded. Successful cache reuse revalidates source/backend/template hashes and is not an extraction benchmark.

- Network-disabled full integration: `work/phase2-x86/runs/381d411b63fa4ff891f37caa2c1d346a`; summary `work/phase2-x86/phase4-evidence.json`.
- Calibration: threshold **39**, 2/2 known correct acceptances, 0/1 unknown acceptances. One unknown gives **100-percentage-point FPIR resolution**; this cannot establish 1% population performance.
- Test: 4/4 known correct acceptances, 0 known wrong/rejected, 0/1 unknown acceptances, rank-1 4/4, precision 4/4; no unavailable/enrollment failures. These are tiny exploratory finger-level counts, not person-level/generalization claims or accuracy requirements.
- CLI run/readbacks: `work/phase4-cli-evidence.json`, run `2731f8fbf63a497ca1ea8699d0e8f842`. Actual `run`, `calibrate`, `link`, `evaluate`, and `report` commands/readbacks passed using explicit selectors.
- Isolation: `work/phase4-isolation/` contains copied result, mount context, exact-parity checks and subsequent private evaluation/report paths. It uses the earlier genuine run `dcef0b324bcb4ae7b231d563e73da77e`; the newer integration run intentionally has unrelated opaque IDs.

Isolation command used `docker run --rm --platform linux/amd64 --network none`, mounting only installed wheel environment at `/runtime:ro`, copied schema-2 package at `/attack:ro`, exact NBIS binaries at `/nbis:ro`, and output directory at `/output`. It invoked `/runtime/bin/python -I -B -c 'from fplink.cli import app; app()' link --attack-dir /attack --output /output/result --nbis-bin-dir /nbis --offline`. No repository, raw data, catalog or private run was mounted. All 25 scores and five predictions matched byte-for-byte; private evaluation happened afterward in the normal environment.

Local ignored artifacts retain scientific/backend fingerprints, hashes, policy/support, actual ordered scores, failure evidence, metrics and timings. Container paths use `/workspace`; preserve mount locations. Reports distinguish matching wall window, summed overlapping process durations, complete linkage time and enrollment/cache evidence; emulation/tiny data preclude throughput claims.

## Work-Item Sync

README/context docs, PRD/FDD/plan and canonical proofs describe implemented behavior. Narrow stage sealing lives in `protocol/stages.py`; descriptive sweep is JSON rather than CSV. Matplotlib is the only added direct runtime dependency; no pandas/scikit-learn/neural framework was needed. Plan tasks/gates are checked with actual evidence.

## Review Loop

Two delegated harness-review rounds resolved workflow receipt/cross-stage/current-tool validation, blocked-workflow readback, fixed-mode scoring-loss status, and strict calibration YAML runtime/root validation. Focused regressions cover each. Reviewer identified no other blocking findings; tests were run by the primary agent.

## Done Definition

- [x] All six phases/gates implemented; original Phase 1–3 contracts retained.
- [x] Required checks, genuine experiment and independent isolation passed.
- [x] Review fixes and documentation synchronized.
- [x] All 8 FR / 27 AC have actual proof paths; work-item and requirements gates pass.

Installed implementation scanning assumes Git; this workspace has no `.git`. Final scans used a bounded temporary Git mirror of source/tests/work-item docs, supplemented by an explicit nested criterion/status/reference/proof audit. No root filesystem scan or repository initialization occurred. NIST, DeepPrint production, generalized recovery, and Colab remain later roadmap scope.
