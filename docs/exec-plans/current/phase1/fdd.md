# Phase 1 — Development Environment and Application Shell - Functional Design Document

## 1. Executive Summary

Build a small installable Python package with a Typer CLI, Pydantic configuration, and local workspace services. Configuration validation and workspace initialization work; experimental stages remain explicit nonzero placeholders. Core services have no CLI dependency so Colab can call them later.

## 2. Requirements & Assumptions

[requirements.yml](requirements.yml) remains canonical. This design covers FR-001 through FR-005; section 13 maps every acceptance criterion to verification.

Use the agreed Python 3.11 baseline and tooling. No network requests, backend installation, scientific processing, or real biometric data are needed at application runtime in this phase. Dependency installation may use network access. No feature flags or hosted telemetry apply.

Assume single-process workspace setup. Concurrent experiment orchestration and run-level resume semantics are deferred. The latest user direction makes Colab the eventual delivery environment; the shell remains the initial development interface.

## 3. Repository Context Summary

At intake, only specifications, harness documentation, and ignore rules existed; there was no application code to preserve or migrate. Relevant boundaries are configuration, CLI adaptation, and workspace persistence. Avoid empty backend modules or a plugin framework before those phases start.

[Stack](../../../STACK.md) and [tooling](../../../TOOLING.md) select uv, `uv_build`, Ruff, ty, pytest, pytest-cov, and Hypothesis. [Operations](../../../OPERATIONS.md) requires local artifacts and honest platform status. Resource versions and backend hardware compatibility remain unverified and outside this phase.

## 4. Proposed Design

### 4.1 Component Roles & Interactions

| Component | Responsibility |
| --- | --- |
| `pyproject.toml`, `uv.lock`, `.python-version` | Python 3.11, compatible resolved dependencies, build metadata, dev tools, console entry point |
| `src/fplink/__init__.py` | Minimal package import; no environment setup or scientific imports |
| `src/fplink/cli.py` | Typer command tree, option-to-config mapping, presentation, exit-code translation |
| `src/fplink/config.py` | Typed models, YAML loading, explicit override merge, validation, path normalization |
| `src/fplink/workspace.py` | Directory preflight/creation and safe resolved-config snapshot publication |
| `src/fplink/errors.py` | Narrow configuration, workspace, and unimplemented-stage errors |
| `configs/`, `tests/`, `README.md` | Example inputs, offline checks, concise setup and limitations |

Base dependencies are Typer, Pydantic, and PyYAML. Defer scientific dependencies until used; do not add PyTorch or model downloaders. Resolve actual compatible versions when implementing, commit `uv.lock`, and constrain the build backend to a bounded compatible release series (0.13.x verified during implementation). Expose `fplink = fplink.cli:app`; obtain version from installed package metadata, with no duplicated version constant.

### 4.2 State & Data Flow

`defaults → safe YAML mapping → explicit CLI overrides → typed validation → normalized paths → validated config`

`config validate` returns the validated effective configuration without writes. `workspace init` passes it to workspace services and publishes the snapshot. Neither action invokes experimental commands. Placeholder commands validate their own supplied inputs, then return the unimplemented status without workspace creation.

### 4.3 Lifecycle & Ownership

The caller owns configuration inputs. Config services return a fresh validated model; workspace services own only the selected workspace directories and snapshot. All stage directories start empty. No run IDs, truth, resource locks, metrics, or simulated successful runs are created.

CLI imports core services; core services never import Typer or execute on import. Application functions raise domain errors rather than terminating the interpreter.

### 4.4 Alternatives Considered

- CLI-only configuration logic is initially shorter but blocks direct reuse; use plain callable services instead.
- Making `bootstrap` initialize only folders would misrepresent its resource-install contract; retain it as a placeholder and add explicit shell commands.
- Overwriting a shared workspace snapshot simplifies setup but loses provenance; reject different settings and recommend a new workspace.
- A database, dependency injection framework, and backend registry provide no Phase 1 value; use typed models and functions.

## 5. Interfaces

CLI commands added for working shell functionality:

```text
fplink --help | --version
fplink config validate [--config PATH] [configuration overrides]
fplink workspace init [--config PATH] [configuration overrides]
```

Validation prints normalized YAML to stdout. Initialization prints the workspace and snapshot paths. Errors go to stderr. Exit codes: `0` success/help/version; `2` invalid arguments/configuration; `1` filesystem failure; `3` stage not implemented. Invoking the root with no command shows help and exits zero. Help/version must bypass required-stage validation and never write.

Expose the specification's full command tree, with help for each leaf:

| Commands | Inputs exposed now |
| --- | --- |
| `bootstrap`, `doctor` | Backend selection and work directory |
| `datasets fetch`, `datasets inspect` | Dataset selection, work directory, applicable local dataset inputs |
| `run`, `prepare` | Config and applicable dataset/protocol/runtime overrides |
| `extract`, `calibrate` | Required run directory, backend selection |
| `link` | Required attack directory and output path |
| `evaluate` | Required run directory and predictions path |
| `report` | Required run directory |

Provide the section 4 controls where applicable: `--offline/--no-offline`, `--resume/--no-resume`, `--workers`, `--device`, `--allow-partial/--no-allow-partial`, backend/dataset selectors, seed, work directory, and resource path/URL overrides. Selectors accept `--backend nbis|deepprint|all`; `all` normalizes to `[nbis, deepprint]`. Do not require dataset configuration for template-only `link` or existing-run commands. `doctor` explicitly reports that backend checks are not implemented; it does not report readiness.

Proposed Python interfaces (project contracts, not upstream APIs):

```python
resolve_config(config_path: Path | None, overrides: Mapping[str, object]) -> AppConfig
serialize_config(config: AppConfig) -> str
initialize_workspace(config: AppConfig) -> WorkspaceResult
```

Overrides use nested model field mappings and contain only explicitly supplied values. CLI options use absence sentinels, with false booleans retained. Merge mappings recursively; replace lists/scalars. Resolve after merging so a CLI-provided NIST root can satisfy a YAML NIST selection. YAML keys are never executed as Python objects.

## 6. Data Model & Storage

Use nested Pydantic models with unknown fields forbidden, finite numeric validation, and strict booleans/integers. Reject non-mapping YAML, duplicate mapping keys, unsafe tags, and invalid nested values. Empty YAML means defaults. Report field paths without dumping the full document.

| Model/fields | Defaults and validation |
| --- | --- |
| `dataset` | `name=fvc2002-db1-b`; root, manifest, finger position, capture types, A/B devices as in specification; allow only supported dataset names |
| `protocol` | `seed=733`, mode derived from dataset unless explicit; `calibration_fraction=0.30`; union fractions `0.60/0.20/0.20`; distinct impressions and duplicate-hash prohibition enabled |
| `protocol.smoke_counts` | Calibration: overlap 2, A-only 1, B-only 1; test: overlap 4, A-only 1, B-only 1; active in smoke mode instead of fractional allocation |
| `backends` | Default `[nbis]`; nonempty unique entries from `nbis`, `deepprint` |
| `calibration` | `method=search_fpir`, `target_fpir=0.01`; optional finite fixed threshold required only for fixed mode |
| `runtime` | `work_dir=./work`, workers 4, device `auto`, offline/resume/allow-partial false; positive workers and enumerated device |
| `resources` | Optional archive, FVC URL, NBIS bin directory, checkpoint, and source directory; no assumed upstream hashes, filenames, or URLs |

Map `--dataset-root` and `--nist-root` to `dataset.root`, `--manifest` to `dataset.manifest`, and section 4 resource overrides to `resources`. Reject conflicting explicit root aliases. NIST requires root or manifest; if both are supplied retain both for later adapter interpretation. Roots/source/bin directories must exist as directories; manifests, archives, and checkpoints must exist as files when explicitly supplied. Validate no biometric contents in Phase 1.

Calibration fraction is strictly between zero and one. Union fractions are positive and sum to one within absolute tolerance `1e-9`. FPIR is in `[0, 1]`. Smoke counts are positive integers. FVC defaults to smoke mode; NIST defaults to main mode. Examples contain explicit modes; NIST uses a clearly documented local root placeholder requiring replacement. No capture selection or partition creation happens yet.

Resolve every relative user path against the invocation working directory, including YAML paths; document this consistently. Expand `~` without environment-variable interpolation; reject a workspace-root symlink before normalization as invalid configuration. Snapshots contain absolute normalized paths and concrete modes, making reload independent of working directory. Reject a workspace that equals, contains, or lies within a supplied dataset root, or contains a supplied manifest/archive/checkpoint/source/bin path; setup must not write into or repurpose input assets. Workspace-managed children and snapshot must not be symlinks.

Persist only `<work_dir>/config.resolved.yaml`, using safe YAML serialization of JSON-compatible model data. `WorkspaceResult` contains the workspace path, snapshot path, and whether initialization changed anything. Ignore generated assets and environments; keep source, example YAML, and `uv.lock` tracked.

## 7. Consistency & Transactions

Validate everything before writing. Preflight the workspace, five child directory names, existing snapshot, symlink/overlap constraints, and collisions. Existing identical validated snapshots are reusable; different, malformed, or unreadable snapshots are errors with guidance to choose another workspace. There is no force-overwrite option.

Create missing directories idempotently. Write the snapshot to a temporary file in the workspace, close it, then publish without replacing an existing destination using an atomic exclusive filesystem operation. If another snapshot appears, compare rather than overwrite. Remove owned temporary files on failure. A failed filesystem operation can leave empty created directories; report failure and permit retry. Never remove preexisting content or claim a multi-directory transaction.

## 8. Caching Strategy

No application caching is implemented. Workspace cache directories are reserved but empty; uv manages its own dependency cache. Resource and extraction cache validation belong to later phases.

## 9. Performance & Scalability Posture

Configuration and directory setup are small local operations with no performance budget. Avoid scientific imports and hardware probing on CLI startup. No throughput, backend support, or GPU claims are made.

## 10. Failure Modes & Resilience

- Missing/malformed YAML, unknown options, invalid fractions, or missing NIST input: exit `2` with field/path context and no writes.
- Unsupported scientific/resource command: exit `3` after argument validation; name the unimplemented stage without synthetic outputs.
- Permissions, collisions, unsafe workspace layout, or snapshot mismatch: exit `1` with the affected path and recovery advice; preserve existing data.
- Interrupted setup: retain existing directories, clean owned temporary files where possible, and safely retry.

Do not expose tracebacks for expected domain errors. Do not catch unexpected programming failures as successful execution. No retry/network behavior is introduced.

## 11. Observability

Print concise local status only. Validation emits config; setup emits paths; placeholders state limitations. No hosted telemetry, experiment metrics, resource provenance files, or persistent logs are created. README verification notes record actual shell/platform checks without implying backend support.

## 12. Security & Privacy

Use safe YAML, local files, and no subprocesses for shell services. Treat configuration/snapshots as local operational artifacts; do not echo their contents in error messages or publish them as experiment reports. No secret-bearing configuration fields are introduced. Biometric data, templates, weights, runs, and custom workspaces stay out of commits; README explains ignoring custom workspace paths.

The setup action never edits input datasets. Input directory overlap is rejected in both directions, including backend source/bin directories. Resource URL overrides reject embedded credentials, queries, and fragments to avoid persisting access secrets. Reserved child symlinks and input/workspace overlaps are rejected. Assume a trusted local single-user filesystem; defending against hostile concurrent path replacement is outside this phase.

## 13. Testing Strategy

| Requirement | Acceptance criteria | Evidence to produce during implementation |
| --- | --- | --- |
| FR-001 | AC-001, AC-002, AC-003 | Locked Python 3.11 sync, wheel/sdist build, clean wheel installation, metadata version match, no neural/native dependencies |
| FR-002 | AC-004, AC-005, AC-006 | Typer runner and subprocess checks for every command's help/status; Python service calls; absence of stage artifacts |
| FR-003 | AC-007, AC-008, AC-009 | Safe-loader/model cases, recursive precedence including explicit false, defaults/enums, snapshot normalization |
| FR-003 | AC-010, AC-011 | Missing/valid local NIST inputs, invalid fractions/workers, both example configs, exact smoke counts |
| FR-004 | AC-012, AC-013 | Temporary-workspace initialization/repeat, custom paths, config serialization/reload equality from another directory |
| FR-004 | AC-014, AC-015 | No writes on invalid config; injected filesystem failures, collisions/symlinks/overlaps, snapshot conflict, read-only help/version; blocked network in tests |
| FR-005 | AC-016, AC-017 | Ruff lint/format, ty, offline pytest, build; behavior-focused regression tests and gate results |
| FR-005 | AC-018, AC-019 | README walkthrough, updated context docs, ignore-pattern audit preserving tracked inputs/lock |

Register `integration` and exclude external tests from ordinary checks. Tests use temporary synthetic files; inject write failures instead of relying on host permission behavior. Use Hypothesis for precedence/path/config round-trip properties where useful, and pytest-cov to inspect untested branches without an arbitrary percentage gate. Verify the wheel outside the source tree to catch accidental source imports. Run the exact commands in `docs/TOOLING.md`; record actual platforms tested. No real FVC/backend integration is required for this shell.

## 14. Backwards Compatibility

No released application or persisted schema exists. Introduce these contracts as the baseline; do not alter `linkage.md` silently. Later resource/stage implementations replace placeholders while retaining command names. Phase 1 workspace snapshots are setup records, separate from future immutable per-run snapshots. Colab will call the same services; no notebook runtime dependency is added now.

## 15. Risks & Mitigations

- Broad config schema grows speculative behavior: model documented controls only; defer resource verification and scientific execution.
- Snapshot conflicts obstruct configuration iteration: use separate workspaces in Phase 1; later run-scoped snapshots support multiple experiments.
- Platform-specific publication semantics: verify exclusive snapshot creation on actual test hosts and fail explicitly where unsupported.
- Harness traceability script inspects only top-level acceptance criteria while the documented schema nests them: retain canonical nested requirements and additionally verify every nested AC appears in this design. Do not modify the harness installation.

## 16. Open Questions & Follow-ups

No blocking design questions. During implementation resolve compatible dependency/build-tool releases and record actual platform checks. Later phases own upstream provenance, backend/environment checks, stage execution, and run-level snapshot/resume semantics. Work remains under this local work item and follows repository review policy.

## 17. References

- [PRD](prd.md) and [canonical requirements](requirements.yml).
- [Roadmap](../../phases.md), especially Phases 1 and 8.
- [Specification](../../../../linkage.md), sections 3–4, 7, and 12–13.
- [Architecture](../../../../ARCHITECTURE.md), [design principles](../../../DESIGN.md), and [core beliefs](../../../design-docs/core-beliefs.md).
- [Stack](../../../STACK.md), [tooling](../../../TOOLING.md), [testing](../../../TESTING.md), and [security](../../../SECURITY.md).
