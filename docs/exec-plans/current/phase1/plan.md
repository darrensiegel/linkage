# Phase 1 — Development Environment and Application Shell - Delivery Plan

Scope and reference artifacts:

- [PRD](prd.md), [FDD](fdd.md), and [canonical requirements](requirements.yml).
- [Project roadmap](../../phases.md); the phases below are internal to roadmap Phase 1.

## Scope

Deliver the installable package, configuration services, safe workspace setup, CLI shell, and development checks. Keep downloads, native/neural backends, experiment execution, and Colab conversion in their later roadmap phases. Preserve source datasets and existing workspace contents; never fabricate scientific outputs or resource provenance.

## Clarifications & Default Assumptions

- Python 3.11 with uv, `uv_build`, Ruff, ty, pytest, pytest-cov, and Hypothesis; resolve compatible versions during implementation and retain `uv.lock`.
- Working commands are `config validate` and `workspace init`; experimental commands remain explicit placeholders. Core services remain callable without Typer.
- Follow FDD defaults, current-directory path resolution, config precedence, snapshot preservation, and exit codes. Validation is read-only; initialization persists the snapshot.
- No feature flags, hosted telemetry, performance budget, external tracker, or backend-readiness claims. Record work and review evidence locally.
- Keep requirement status/proofs honest: planning coverage is not implementation verification. The installed traceability tool misses nested AC records; supplement its gates with explicit nested coverage checks.

## Phase 1: Package and Toolchain Foundation

- Goal: Establish a reproducible installable package and executable development gates.
- Tasks:
  - [x] Add `pyproject.toml`, `.python-version`, `src/fplink/__init__.py`, and minimal `cli.py` with help/version and the console entry point.
  - [x] Resolve Typer, Pydantic, and PyYAML as base dependencies; add the agreed dev group and commit `uv.lock`. Keep neural/scientific packages out until used.
  - [x] Configure Ruff, ty, pytest discovery, and the opt-in `integration` marker. Audit ignores for environments/builds/assets while preserving source/config/lock files.
- Testing Tasks:
  - [x] Check locked sync leaves the lock unchanged; verify metadata/version agreement and read-only help/version.
  - [x] Build wheel/sdist and verify wheel installation outside the source tree in a clean local environment, without native/neural dependencies.
  - Commands: `uv sync --locked --group dev`, `uv run fplink --help`, `uv run fplink --version`, `uv build`; use `uv venv` and `uv pip install --python <clean-env-python> <wheel>` for the wheel check.
- Definition of Done: Package installation, CLI entry point, and initial checks work; dependency/build versions are recorded. Covers FR-001: AC-001, AC-002, AC-003; ignore rules establish AC-019.
- Gate: Locked setup, lint/format, type checks, initial tests, and build pass; no unverified backend support claims.
- Dependencies: Existing PRD/FDD only.
- Parallelizable Work: README setup draft and ignore audit can proceed alongside packaging once project names/tool choices are fixed.

## Phase 2: Configuration Services and Examples

- Goal: Resolve validated effective settings independently of CLI parsing.
- Tasks:
  - [x] Add `errors.py` and `config.py` with the FDD nested models, defaults, finite/range constraints, and safe YAML loader rejecting duplicate keys and unknown fields.
  - [x] Implement recursive defaults/YAML/explicit-override merging, preserving false values; normalize backend selection, derived modes, and paths after merging.
  - [x] Validate supplied input path types, NIST root/manifest requirements, and conflicting root aliases without reading biometric contents.
  - [x] Implement serialization and add both example configs with exact FVC smoke counts and documented NIST input substitution.
- Testing Tasks:
  - [x] Cover malformed/unsafe/non-mapping YAML, duplicate keys, unknown fields, invalid types/fractions/workers/enums, and nested precedence including explicit false.
  - [x] Verify defaults, missing/valid synthetic NIST inputs, examples, and normalized snapshot round trips from a different working directory.
  - [x] Use Hypothesis for useful merge/round-trip properties; keep all fixtures synthetic and tests offline.
  - Command: `uv run pytest tests/test_config.py -q` plus lint/format/type checks.
- Definition of Done: `resolve_config` and `serialize_config` satisfy FR-003: AC-007, AC-008, AC-009, AC-010, AC-011; configuration tests contribute to AC-017.
- Gate: Config behavior and examples pass checks without filesystem writes or backend imports.
- Dependencies: Phase 1 package/tooling gate.
- Parallelizable Work: CLI command inventory and synthetic workspace fixtures can be drafted against the FDD interfaces; avoid concurrent changes to shared models.

## Phase 3: Workspace Initialization and Snapshot Safety

- Goal: Initialize local workspace state without altering input assets or completed settings.
- Tasks:
  - [x] Add `workspace.py` and `WorkspaceResult`; preflight input/workspace overlap, reserved symlinks, file/directory collisions, and existing snapshots before mutation.
  - [x] Create the five workspace directories idempotently; publish the normalized snapshot using temporary-file writing and exclusive atomic publication.
  - [x] Reuse identical snapshots, reject different/malformed snapshots, and clean owned temporary files. Preserve existing contents and report partial empty-directory creation on failures.
- Testing Tasks:
  - [x] Verify default/custom layout, repeated initialization, existing-file preservation, snapshot equality/reload, conflicts, symlinks, overlaps, and collisions.
  - [x] Inject permission/publication failures and a destination-appeared race; assert no overwrite and safe retry. Confirm invalid config never reaches mutation.
  - Command: `uv run pytest tests/test_workspace.py tests/test_config.py -q` plus lint/format/type checks.
- Definition of Done: Python workspace services satisfy FR-004: AC-012, AC-013, AC-014; filesystem regressions contribute to AC-017.
- Gate: Safety and failure-path tests pass; no run/provenance/scientific artifacts are generated.
- Dependencies: Phase 2 validated configuration and serialization contracts.
- Parallelizable Work: CLI adapters may proceed against stable service contracts; README workspace examples can be drafted separately.

## Phase 4: Complete CLI Shell

- Goal: Expose working shell operations and honest placeholders for the full command tree.
- Tasks:
  - [x] Wire `config validate` and `workspace init` to services; implement stdout/stderr presentation and domain-error translation with FDD exit codes.
  - [x] Add every specification command/group with applicable stage inputs, explicit override mapping, backend/device selectors, and paired boolean controls.
  - [x] Keep template-only/existing-run commands independent of dataset configuration. Make root/no-command help and help/version read-only; placeholders return exit 3 with no writes.
- Testing Tasks:
  - [x] Parameterize help and valid placeholder invocations across every leaf command; test required arguments, unknown options, invalid settings, explicit false values, and NIST overrides.
  - [x] Exercise working commands through Typer and installed-console subprocesses; assert expected output streams/status and unchanged files for help/version/validation/placeholders.
  - [x] Block runtime network access in tests; verify no resource installation, dataset mutation, or fabricated provenance.
  - Command: `uv run pytest tests/test_cli.py -q` plus all existing unit tests and lint/format/type checks.
- Definition of Done: FR-002: AC-004, AC-005, AC-006 and FR-004: AC-015 are covered; CLI integration completes AC-008, AC-009, AC-014, AC-017.
- Gate: Full command surface and shell workflows pass with no implied backend readiness or experimental success.
- Dependencies: Phases 2 and 3 services; Phase 1 metadata/entry point.
- Parallelizable Work: Documentation walkthrough and review preparation can proceed once CLI names/output contracts are stable.

## Phase 5: Verification, Documentation, and Handoff

- Goal: Deliver an independently reproducible shell with concise evidence and current repository guidance.
- Tasks:
  - [x] Finish README setup, configuration precedence/path rules, workspace examples, custom-workspace ignores, placeholder limitations, and actually tested platform notes.
  - [x] Update relevant architecture/tooling/testing/interface/status docs to describe the implemented shell while retaining the Phase 8 Colab direction.
  - [x] Review changes under `docs/CODEREVIEW.md`; resolve correctness/security findings and record checks, artifact locations, limitations, and AC evidence in this work item.
- Testing Tasks:
  - [x] Run the full gate below, inspect coverage for missing behavioral branches without imposing a percentage, and repeat clean wheel installation against final artifacts.
  - [x] Follow README commands from a fresh local environment; confirm examples and snapshot round trips. Audit ignores and all 19 canonical ACs against real proof.
  - [x] Run harness plan/work-item validation and an explicit nested FR/AC coverage check; do not rely solely on the installed script's top-level scan.
- Definition of Done: FR-005: AC-016, AC-017, AC-018, AC-019 pass; final packaging reconfirms AC-001, AC-002, AC-003. All remaining ACs have actual verification evidence, and unsupported platforms/backends remain clearly identified.
- Gate: All applicable checks pass and review findings are resolved. If a platform cannot be tested, record that limitation rather than claiming support.
- Dependencies: Phases 1–4 completed.
- Parallelizable Work: Documentation review and evidence audit are independent; final checks run against the same completed file state.

## Parallelization Notes

Implement dependencies in order; parallel opportunities above describe independent files/contracts and do not require multiple agents. Serialize edits to package metadata, lockfiles, models, and CLI registration. Keep tests with each behavior rather than deferring them to handoff. No resource acquisition or later-roadmap work is included.

## Phase Gate Summary

| Gate | Required outcome |
| --- | --- |
| A — Package | Locked Python 3.11 setup, help/version, clean wheel install, initial quality checks |
| B — Config | Safe validated merge, normalized paths, examples, offline tests |
| C — Workspace | Idempotent layout, preserved snapshots/inputs, failure recovery |
| D — CLI | Full discoverable command tree, working shell actions, honest nonzero placeholders |
| E — Handoff | Complete gates, clean install, README walkthrough, review, all AC evidence |

Final implementation commands, from [tooling](../../../TOOLING.md):

```bash
uv sync --locked --group dev
uv run ruff check .
uv run ruff format --check .
uv run ty check
uv run pytest -m "not integration"
uv build
```

Source implementation has proceeded sequentially through all five internal phases. All runtime completion gates pass in isolated Linux x86-64 (emulated) and ARM64 containers after resolving the host toolchain limitation; see [execution record](execution.md) for tests, review, and requirement evidence. Native macOS and scientific backends remain untested.
