# Phase 1 Execution Record

Work item: `docs/exec-plans/current/phase1`; scope: all five internal plan phases, sequentially.

## Scope from plan.md

Package/tooling → configuration → workspace safety → CLI → verification/handoff. No resource acquisition, backend execution, or experiment results.

## Implementation Blocks

- [x] Phase 1: installable `src/fplink` package, console metadata/version, Python 3.11, uv lock, base/dev dependencies, configured checks.
- [x] Phase 2: typed config, safe YAML, explicit precedence, path normalization, FVC/NIST examples, offline tests.
- [x] Phase 3: directory preflight, input isolation, idempotence, exclusive snapshot publication, failure cleanup and regression tests.
- [x] Phase 4: working config/workspace actions, complete command help, explicit placeholders, output/exit contracts, CLI/subprocess tests.
- [x] Phase 5: README/context sync, package/ignore walkthroughs, review closure, and requirement evidence.

## Test Blocks

- [x] Preflight work-item validation passed before coding.
- [x] Required repository gates passed on both Linux architectures.
- [x] Behavior tests, clean-wheel checks, coverage review, and results captured below.

## Verification Results

Host shell initially had Python 3.9.6 only, no uv, and DNS failure for `astral.sh`. Implementation proceeded in source order with provisional gates. An existing Docker image provided network access for isolated tool installation, resolving the blocker; no global host packages were installed.

Final environments: uv 0.13.1, Python 3.11.17, Linux ARM64 and Linux x86-64 (Docker emulation on the ARM64 host). The x86 image was `python:3.11-slim` at digest `sha256:e88e9763f943ec1834f992a4b51e0f24500486803e8bc534e5767af9ea65f6ce`. Tools/caches/environments stayed under `/private/tmp/hb38-runtime`; repository source was mounted at `/workspace`. Set `PYTHONOPTIMIZE=0` to avoid the existing ARM image's inherited optimized-assertion warning.

| Verification | Result |
| --- | --- |
| `uv sync --locked --group dev` | Passed; SHA-256 comparison confirmed `uv.lock` unchanged |
| `uv run ruff check .` | Passed |
| `uv run ruff format --check .` | Passed |
| `uv run ty check` | Passed |
| `uv run pytest -m "not integration"` | 88 passed on each Linux architecture |
| `uv run pytest -m "not integration" --cov=fplink --cov-report=term-missing` | 88 passed; 97% application coverage on ARM64 |
| `uv build` | Wheel and sdist built successfully on each architecture |
| Clean wheel installation outside source tree | Passed on both; final x86 wheel reinstalled and import confirmed from wheel environment |
| README/workspace walkthrough | Initialization, identical repeat, and snapshot reload passed in clean x86 wheel environment |
| Ignore audit in disposable Git repository | Generated assets ignored; source, examples, project metadata, and lock retained |

Resolved principal versions: Typer 0.27.3, Pydantic 2.14.1, PyYAML 6.0.3, Ruff 0.17.1, ty 0.0.89, pytest 9.1.1, pytest-cov 7.1.0, Hypothesis 6.170.1. Exact transitive runtime/dev dependencies are retained in `uv.lock`; build backend is bounded to tested `uv_build` 0.13.x.

Built artifacts: `dist/fplink-0.1.0-py3-none-any.whl` and `dist/fplink-0.1.0.tar.gz` (ignored). Native macOS, NBIS, DeepPrint, accelerators, and Colab remain untested; Linux x86 results use emulation rather than physical x86 hardware.

## Work-Item Sync

- [x] PRD/FDD/plan and repository context reflect implemented shell behavior and verified limits.
- [x] All canonical nested AC records have proof references; no scientific-stage completion claims.
- Installed final requirement commands passed in a disposable source/docs mirror with a Git-root marker, bounding the verifier's upward root search because this workspace has no `.git`. A separate audit checked all 19 nested AC statuses/proofs and FDD/plan coverage, since the installed script scans only top-level AC records. Documentation links and harness contract validation also pass.
- Additional explicit safeguards: workspace root symlinks rejected before normalization; input directory overlap rejected in both directions; FVC URL overrides reject credential/query/fragment-bearing URLs.

## Review Loop

- Round 1 findings: missing lock/runtime gates; root-symlink normalization bypass; backend home-path inconsistency. Resolved with real lock/toolchain verification, pre-resolution guard and regression, and home expansion and regression.
- Post-test round findings: absent CLI options generated empty overrides that hid malformed YAML. Eight regressions failed before the fix and passed afterward; empty override sections are now omitted.
- Final source confirmation: reviewer found no remaining blocking source findings. Updated counts/evidence and final x86 checks completed afterward.

## Done Definition

- [x] All five internal phase tasks complete.
- [x] Tests, build/install, quality gates, and review pass.
- [x] Work-item validation and requirements checks complete, with supplemental nested-AC auditing.
- [x] Remaining platform/backend limitations documented.
