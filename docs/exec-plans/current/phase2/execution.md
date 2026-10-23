# Phase 2 Execution Record

Work item: `docs/exec-plans/current/phase2`; all six internal phases completed sequentially.

## Scope from plan.md

Investigate upstream → safe resources/catalog → FVC → NBIS → isolated DeepPrint → commands, verification, and handoff. Scientific stages remain deferred.

## Implementation Blocks

- [x] Phase 1: inspected publisher/source/model instructions and performed genuine probes; findings are in [investigation](investigation.md) and `src/fplink/resource_definitions.json`.
- [x] Phase 2: bounded transfers/extraction, redaction, hashes, atomic catalog, mutation guard, operation history, managed-input checks, and independent outcomes.
- [x] Phase 3: publisher FVC retrieval and read-only local root/archive imports; 80 images and metadata validated; NIST fetch rejected before writes/network.
- [x] Phase 4: official NBIS acquisition, copied-source build/patch/log, local binary import, checked tools, and lossless genuine sample extraction/scoring.
- [x] Phase 5: inspected/pinned DeepPrint source/checkpoint, hash-locked isolated CPU worker, strict restricted loading, upstream preprocessing/scoring, and genuine inference.
- [x] Phase 6: working fetch/bootstrap/doctor, requested-depth/partial policy, config precedence, offline reuse, preserved setup history, and concise documentation.

## Test Blocks

- [x] Preflight and final harness checks; canonical requirements audited separately because the installed verifier only reads top-level ACs.
- [x] Offline safety, archive/link/path attacks, corrupt catalog, pin/worker/environment invalidation, errors/timeouts, partial continuation, local import, and read-only command regressions.
- [x] Real public retrieval, both genuine backend checks, network-disabled cache reuse, and package-install smoke checks.

## Verification Results

Python 3.11.17 and uv 0.13.1 in isolated Linux containers; no global host installs. Linux x86-64 ran under Docker emulation on an ARM64 host. Native macOS remains untested.

| Gate | Result |
| --- | --- |
| `uv sync --locked --group dev` | Passed |
| `uv run ruff check .` / `ruff format --check .` | Passed |
| `uv run ty check` | Passed |
| `uv run pytest -m "not integration"` | 135 passed; 2 integration cases deselected |
| Same offline suite with pytest-cov | 79%; separate neural worker not measured; no percentage gate |
| `uv build` | Wheel and sdist built |
| Fresh wheel environment outside source | Install, version/help, resource definition and worker lock packaging passed |
| Opt-in real integration, Docker `--network none` | Both backend cases passed; 135 offline cases deselected |
| Doctor on real prepared workspace | Both `sample_verified`; complete workspace path/mode/size/mtime snapshot unchanged |
| Review and harness requirements gates | Passed, including separate nested-AC audit |

### Genuine backend evidence

Public FVC retrieval and default upstream NBIS build succeeded. DeepPrint automatic public source/model acquisition and sample verification succeeded in `work/phase2-live`; the final x86 workspace imported those validated assets and created its own worker environment. Actual external inputs/assets remain under ignored `work/`.

Final catalog: `work/phase2-x86/resources.lock.json`. It retains sanitized provenance, observed SHA-256, source/model revisions, commands, build patch/log, worker inventory/lock, platform/device, sample hashes, and artifact manifests. Operation settings/outcomes live under `work/phase2-x86/downloads/operations/`. Paths inside catalogs use the verified container mount `/workspace`; reuse that mount rather than relocating environments.

| Backend | Actual evidence on FVC 101_1 / 101_2 |
| --- | --- |
| NBIS 5.0.0 | 33/24 minutiae; BOZORTH3 score 60; lossless JPEG route and default coordinates; Linux x86-64 and native Linux ARM64 CPU |
| DeepPrint pinned release | Float32 512-dimensional concatenation of normalized 256-component branches; combined norm √2; raw dot score 1.1251473426818848; Linux x86-64 CPU |

Final sample outputs: `work/phase2-x86/cache/feasibility/nbis/8811c978b1ec4ad18406a41176263386/` and `.../deepprint/356870ee390f4e689874da7265ed5849/`. Sample JSON includes exact checked commands, timing, input hashes, and artifact locations. These are feasibility checks, with no threshold, accuracy, or NIST inference.

Verified resource commands (within the Python/uv container):

```bash
uv run fplink datasets fetch --work-dir work/phase2-live
uv run fplink bootstrap --backend deepprint --work-dir work/phase2-live --device cpu --verify-sample
uv run fplink bootstrap --backend nbis --work-dir work/phase2-x86 --device cpu --verify-sample
uv run fplink bootstrap --backend all --work-dir work/phase2-x86 --device cpu --verify-sample --offline
uv run fplink doctor --backend all --work-dir work/phase2-x86 --device cpu --verify-sample --offline
```

The final integration command used `FPLINK_RUN_INTEGRATION=1 FPLINK_INTEGRATION_BACKEND=all FPLINK_INTEGRATION_OFFLINE=1 FPLINK_INTEGRATION_WORK_DIR=/workspace/work/phase2-x86 uv run pytest -m integration -q`, inside `python:3.11-bookworm` with `--network none`. Native build prerequisites were provided by that image. Real read-only doctor was additionally checked through its Python service, with bytecode writes disabled.

## Work-Item Sync

PRD questions resolved; FDD reconciled to `AppConfig`, unique staging IDs, pinned source archive, CPU worker, and read-only verification depth. Plan checkboxes and all 7 FR / 24 AC statuses now have evidence. README and repository context describe working resource commands and remaining experimental placeholders. Publisher HTTP and observed-versus-authenticated hash limitations are explicit.

## Review Loop

Delegated repository review found `.tiff` sample selection, malformed successful NBIS output, incomplete catalog validation, and stale upstream pin reuse. All were fixed with regressions. Subsequent review confirmed no blocking source findings; final execution-record staleness was reconciled here.

## Done Definition

- [x] All six phase tasks complete; required quality and validation gates pass.
- [x] Both genuine backends verified; offline integration and read-only doctor pass.
- [x] Review resolved; docs and requirement proofs synchronized.

Follow-ups: canonical manifests/protocols and production extraction/matching remain later roadmap phases. Linux x86-64 CPU is the verified neural route; ARM64 neural support, native macOS, GPU/MPS, and Colab remain unverified. No SD302 acquisition or scientific results are claimed.
