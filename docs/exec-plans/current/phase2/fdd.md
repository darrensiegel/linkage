# Phase 2 — Resource Acquisition and Backend Feasibility - Functional Design Document

## 1. Executive Summary

Extend the shell with safe resource acquisition, provenance, backend installation checks, and an explicit real-sample feasibility check. Keep a single local resource catalog and independent backend outcomes. `doctor` never repairs resources; experiment commands remain placeholders. At least one genuine backend sample check is required to complete this work item.

## 2. Requirements & Assumptions

[requirements.yml](requirements.yml) is canonical: FR-001–FR-007 cover acquisition, provenance, FVC, NBIS, DeepPrint, command behavior, and evidence. Section 13 maps all 24 ACs.

Use Python 3.11 and the repository toolchain. Neural dependencies remain isolated. Public downloads are authorized; restricted datasets, gated terms, system package installation, and source-dataset mutation are excluded. This phase verifies backend feasibility without implementing production enrollment, manifests, calibration, or the experiment.

Working upstream revisions, archive URLs, checkpoint layout, build flags, and preprocessing remain unverified. Their investigation is the first implementation gate; adapters must encode inspected facts rather than speculative upstream APIs. Assume a trusted single-user workspace, with one mutating resource operation at a time.

## 3. Repository Context Summary

`cli.py` currently registers placeholders for backend and dataset commands; `config.py` resolves YAML/explicit overrides; `workspace.py` owns directory setup and an immutable `config.resolved.yaml`. Base dependencies contain no network/image/neural library. Phase 1 has 88 passing tests on Linux containers; backend support is unverified.

Two boundaries need adaptation: `initialize_workspace` rejects changed setup settings and all inputs beneath the workspace. Resource operations need their own history and narrowly permitted, catalog-validated managed inputs. Keep existing `workspace init` behavior and external-input protection intact.

## 4. Proposed Design

### 4.1 Component Roles & Interactions

| Component | Responsibility |
| --- | --- |
| `resources.py` | Typed requests/results, acquisition orchestration, cache/catalog checks, independent backend outcomes |
| `resource_io.py` | Network policy, bounded transfers, hashing, archive validation/extraction, atomic publication, redaction |
| `datasets/fvc.py` | DB1_B acquisition/import and minimal content validation; no canonical manifest |
| `backends/nbis.py` | Verified source build/local-bin preparation, executable checks, small feasibility routine |
| `backends/deepprint.py` | Verified code/model acquisition, isolated environment preparation, local worker invocation |
| `workers/deepprint_worker.py` | Upstream-specific sample inference/scoring using a JSON job and non-pickle outputs |
| Existing config/workspace/CLI modules | Shared option resolution, safe layout access, presentation and exit codes |

Use small functions and Pydantic records, not a plugin framework. Start with standard-library streaming HTTP, archives, hashing, and subprocess tools. Add Pillow for FVC image checks; keep NumPy/model tooling with consumers and neural dependencies outside the base CLI. Resolve and lock any added dependencies during implementation.

Commit a small resource definition containing verified stable publisher locations/revisions and a concise investigation note. A public Drive downloader may be added after upstream verification; it is a replaceable transport behind the same validation policy. Never treat its success status alone as valid model acquisition.

### 4.2 State & Data Flow

Mutating commands: resolve/validate inputs → preflight layout → reserve operation → save operational config → reuse or acquire in staging → validate → publish resource → atomically update catalog → optional sample verification → save outcome.

The only writes allowed before the operational config is saved are the minimal safe directory/operation reservation needed to store it. Invalid input causes no writes. Failed operations retain sanitized diagnostics; valid resources already published remain usable.

Read-only command: resolve inputs → inspect existing catalog/files → hash/executable checks → report status. `doctor` creates no workspace, log, environment, catalog entry, or sample output, and never downloads. Existing sample evidence is recognized only when its full fingerprint still matches.

### 4.3 Lifecycle & Ownership

The workspace owns downloaded/imported copies, builds, virtual environments, and feasibility artifacts. External datasets/binaries/checkpoints/source directories remain read-only references or are copied into staging before modification. A local source directory requiring changes is always copied; patches apply only to the copy and are recorded.

Resource state distinguishes `missing`, `invalid`, `installed`, `sample_verified`, and `blocked`; downloaded/imported/reused describes origin/action, not readiness. A sample failure may leave assets installed while the requested sample operation fails. A blocker records its reason and remedy without inventing a successful artifact.

### 4.4 Alternatives Considered

- Reusing the immutable setup snapshot for every operation blocks normal backend/offline changes; preserve it and add operation-specific snapshots.
- A generic workflow engine or database adds unnecessary state; use bounded filesystem operations and one atomic JSON catalog.
- Installing neural dependencies into the main environment risks breaking NBIS/CLI; use a pinned worker environment.
- Running inference on every doctor invocation violates read-only behavior and makes checks expensive; doctor inspects installed assets and prior evidence, while bootstrap explicitly requests sample verification.

## 5. Interfaces

Project CLI contracts, extending the existing names:

```text
fplink datasets fetch --dataset fvc2002-db1-b [--config PATH] [--work-dir PATH]
  [--dataset-root PATH | --archive PATH | --fvc-url URL] [--offline]
fplink bootstrap --backend nbis|deepprint|all [--config PATH] [--work-dir PATH]
  [--nbis-archive PATH] [--nbis-bin-dir PATH]
  [--source-dir PATH] [--checkpoint PATH] [--offline] [--allow-partial]
  [--verify-sample] [--dataset-root PATH | --archive PATH] [--device cpu|cuda|mps|auto]
fplink doctor --backend nbis|deepprint|all [--config PATH] [--work-dir PATH]
  [--nbis-bin-dir PATH] [--source-dir PATH] [--checkpoint PATH]
```

`--verify-sample` is a new project-level control: default bootstrap prepares resources and checks installation; explicit verification also obtains/reuses FVC and executes the feasibility routines. It does not imply the full experiment works. Support the FVC URL override here when sample acquisition is requested. `--nbis-archive` explicitly distinguishes native source from the FVC `--archive` input.

Use shared defaults/YAML/explicit-CLI precedence, paired boolean options, and current-directory path resolution. Backend commands do not require NIST inputs from unrelated dataset configuration. NIST fetch is rejected before network or workspace mutation, even if a root is supplied. `datasets inspect`, `run`, `prepare`, `extract`, `calibrate`, `link`, `evaluate`, and `report` remain exit-3 placeholders.

Extend `resources` settings with `nbis_archive` and `verify_sample`; retain existing override names. For FVC acquisition choose one explicit source; reject conflicting root/archive/URL choices, including conflicts introduced by YAML. An already registered default cache is not a conflicting explicit source.

Plain Python contracts (project APIs):

```python
fetch_fvc(config: AppConfig) -> ResourceResult
bootstrap(config: AppConfig) -> BootstrapResult
inspect_backends(config: AppConfig) -> BootstrapResult
```

`AppConfig` contains validated effective settings, selected backends, offline/partial policy, and verification depth. `ResourceResult` identifies resource, state, origin/action, paths, fingerprint, reason, and remedy. `BootstrapResult` contains every requested backend outcome and overall `success|partial|failed`.

Preserve exit codes: `0` requested scope succeeded; `1` resource/build/readiness failure; `2` invalid configuration; `3` remaining placeholders. `--allow-partial` permits exit zero only when at least one requested backend reaches the requested depth; the displayed/result status remains partial. No-success outcomes always fail. Doctor returns nonzero for any requested missing/invalid/blocked backend; installed is enough unless a sample requirement is explicitly requested in future.

## 6. Data Model & Storage

```text
work/
  config.resolved.yaml                 # existing setup history, never overwritten
  resources.lock.json                 # versioned schema, current resource catalog
  downloads/operations/<operation-id>/
    config.resolved.yaml              # effective command/options, sanitized
    outcome.json
    build-<backend>.log
  downloads/<resource-id>/<digest>/... # validated archives/source/model payloads
  tools/nbis/<version-platform>/<operation-id>/...
  environments/deepprint/<operation-id>/...
  cache/feasibility/<backend>/<operation-id>/...
```

Operation IDs are opaque unique IDs; no subject identifiers. Platform IDs distinguish architecture, OS, and emulation when known. Generated directories stay under ignored `work/`; document custom workspaces. Keep `runs/` untouched.

Catalog schema version 1 holds resource records keyed by resource/build identity: stable source URL or local provenance, origin, UTC retrieval/import time, SHA-256/size, publisher-hash verification status, managed versus external paths, licenses, revision, environment/build identity, dependency lock reference, commands/patches, preprocessing, and verification evidence. Fields not applicable remain absent/null; no invented hashes or filenames. Hash directory inputs via a deterministic file manifest and record local source modifications rather than claiming an unmodified commit.

Backend feasibility fingerprints include input hashes, code/weights, build or worker dependency lock, preprocessing/scoring configuration, and device/platform. Evidence contains real output metadata, subprocess status, local artifact paths, and a feasibility-only label. Use JSON plus `.xyt` or non-pickle NumPy outputs, never truth or experiment predictions.

For FVC, verify the publisher archive layout, expected 10 fingers × eight impressions, grayscale readability, image dimensions, and documented 500 DPI; save metadata provenance rather than inferring DPI from dimensions. Minimal validation is not the canonical capture manifest. External roots remain referenced read-only; imported archives are hashed and extracted to managed storage.

## 7. Consistency & Transactions

Factor safe workspace-layout preparation out of setup-snapshot equality checks. Resource commands preserve any existing setup snapshot byte-for-byte, even when their backend/offline settings differ. A fresh resource workspace records its effective settings in operation history; `workspace init` retains its original contract.

Permit inputs inside the workspace only when they match a catalog-declared managed asset with a verified fingerprint under its reserved root. Resolve paths, reject unsafe symlinks/overlap, and never use a user-selected directory as a staging/build destination. Corrupt catalog claims do not authorize arbitrary managed writes. External inputs remain immutable.

Use an exclusive mutation guard under the workspace; concurrent mutators fail with actionable guidance rather than merge catalog updates. Clean it on normal/error exit; an interrupted guard requires explicit documented recovery after checking no operation is active. Doctor does not acquire a write guard and sees only committed state.

Transfers use `.part` files; extraction/build/environment setup use unique staging directories. Validate before publishing to a new uniquely named destination, with content fingerprints in the catalog. Write JSON via temporary file plus atomic replacement; preserve old valid catalog entries when new acquisition/build fails. A crash between resource publication and catalog update may leave an unregistered artifact; do not trust it until revalidated. Never delete input files or overwrite a prior verified build to retry.

## 8. Caching Strategy

Hash/validate before reuse. Match source, code/model revision, preprocessing, dependency lock, build recipe, platform, and device as applicable. Reuse successful installation separately from successful sample evidence. Changed/corrupt assets invalidate dependent readiness/evidence rather than inheriting success. Identical validated assets need no transfer/rebuild.

Offline policy covers direct and indirect networking: no HTTP, git fetch/clone, public-model download, dependency resolution, or implicit model-hub access. uv operations use offline mode and local caches/locks. Permit only inspected local-only subprocess paths; if an upstream step cannot satisfy offline policy, return its missing prerequisite/blocker. Offline local import/build remains supported when prerequisites are present. Doctor always uses this local-only policy.

## 9. Performance & Scalability Posture

Stream downloads/hashing and limit image decoding, archive expansion, retries, and subprocess duration. Initial transport defaults: three attempts, 30-second socket timeout, and a 15-minute transfer deadline; transport helper keyword arguments permit bounded overrides; no additional CLI transport controls are exposed. Use explicit resource limits for member count, total expanded bytes, individual files, and image pixels, documented after inspecting legitimate assets. Reject limit violations without publishing partial resources.

Process backends sequentially initially; parallel bootstrap is unnecessary. Record acquisition/build/sample elapsed times for diagnosis, with no throughput benchmark or accuracy target.

## 10. Failure Modes & Resilience

- Publisher unavailable, HTML/quota/login page, restricted terms: fail or mark that backend blocked; provide local import instructions. No arbitrary fallback mirror, dataset change, or access bypass.
- Archive unsafe/corrupt, digest mismatch, stale cache: reject before publication, identify asset, preserve existing valid versions, and provide reacquisition guidance.
- Missing compiler/make/native dependencies: report prerequisites and verified container fallback if available; never invoke system package installation.
- Wrong checkpoint/config/environment or invalid vectors: fail that backend sample check; no training, random vectors, or substituted weights.
- Unsupported device/platform: report precise tested/untested status; NBIS requires no GPU, and selecting CUDA/MPS alone does not prove availability.
- One backend fails: continue remaining requested backends and apply partial policy at the end. Shared workspace corruption is an operation-level failure, not a partial backend success.
- Subprocess failures/timeouts: use argument arrays, checked return codes, captured sanitized diagnostics, and clean staged outputs. No shell-interpolated inputs.

## 11. Observability

Emit concise acquisition/reuse/build/check progress, backend state, blocker/remedy, and local evidence paths. Store sanitized operation outcomes and build logs; do not record tokens or transient signed download URLs, including in captured child output. Doctor prints current observations without persisting them. No hosted telemetry or scientific metrics are introduced.

## 12. Security & Privacy

Treat files as untrusted until validated. Reject archive absolute paths, traversal, duplicate/conflicting destinations, links, devices, and special files before extraction; accept only regular files/directories under staging. Detect disguised error pages by response/content inspection and expected format validation. Preserve notices without accepting gated terms automatically.

Store stable sanitized publisher references, not transient access URLs. Verify supplied publisher checksums when available; locally computed hashes establish provenance, not authenticity. External sources/checkpoints must be explicitly selected and trusted; use restricted weight loading where compatible and never load dataset-provided pickles. Run copied upstream code only after inspection, with project-local working directories/environments. Worker outputs must remain beneath their job directory.

No NIST access, real personal labels, training, or sharing of biometric sample artifacts. Keep sample evidence local and share only sanitized aggregate feasibility notes. If a container is needed, mount source datasets read-only, persist outputs separately, and record image identity.

## 13. Testing Strategy

| Requirement | Criteria | Verification |
| --- | --- | --- |
| FR-001 | AC-001, AC-002, AC-003 | Mock transfers/retries/interruption, adversarial archives/error pages, corruption, cache reuse, offline direct/child boundaries |
| FR-002 | AC-004, AC-005, AC-007 | Catalog provenance/hash checks, redaction, atomic-failure injection, retained licenses, ignored assets |
| FR-002 | AC-006 | Fresh/existing setup, unchanged snapshots, managed-cache reuse, denied external writes and forged/escaping managed paths |
| FR-003 | AC-008, AC-009, AC-010, AC-011 | Publisher integration plus synthetic/local-archive fixtures; counts/image/DPI checks; overrides; network-free NIST rejection |
| FR-004 | AC-012, AC-013, AC-014 | Mock native build/tool failures and offline source import; real NBIS build and lossless sample extraction/scoring when available |
| FR-005 | AC-015, AC-016, AC-017 | Mock source/model/worker acquisition failures; genuine checkpoint/environment/sample verification when available; no neural import in CLI/NBIS |
| FR-006 | AC-018, AC-019, AC-020 | CLI/Python results, explicit-false precedence, read-only doctor, independent outcomes/partial exits, preserved placeholders/history |
| FR-007 | AC-021, AC-022, AC-023, AC-024 | Opt-in genuine sample checks, versioned evidence, documented blockers/import recovery, full toolchain/review/docs gates |

Keep ordinary pytest offline with synthetic metadata, mock tools/transports/workers, and temporary workspaces. Preserve Phase 1 behavior tests; update only the commands deliberately replacing placeholders. Add Hypothesis checks for path/extraction invariants where useful. Verify guard cleanup, catalog corruption, stage interruptions, and no writes/network during doctor, including a missing workspace.

Integration is opt-in. For each available backend, extract templates from two distinct real DB1_B impressions of one finger and invoke actual upstream matching on those templates. NBIS must validate `.xyt` contents and score parsing using documented image/coordinate options; DeepPrint must verify actual vector shape, finiteness, nonzero norm, normalization and scoring direction with frozen upstream preprocessing, `eval()`, inference mode, and no augmentation. These are local feasibility routines, not production adapters or scientific accuracy tests.

At least one backend must pass real-sample verification. Other failures require exact resource/environment evidence and manual-import remedies; if neither works, leave AC-021 unmet. Run locked sync, Ruff lint/format, ty, offline pytest, package build, and repository review. Record actual Linux x86-64 versus emulated/native platform checks; do not imply NIST or accelerator support.

## 14. Backwards Compatibility

Keep Phase 1 config defaults, CLI help/version, setup snapshot preservation, and protected inputs. Add typed resource fields with defaults; existing configs remain valid. Backend commands share resolution logic without acquiring unrelated dataset prerequisites. No silent snapshot migration occurs.

Command behavior changes intentionally for `bootstrap`, `doctor`, and `datasets fetch`; other placeholders retain exit 3. The Phase 2 operation catalog is separate from future immutable run artifacts. Full NBIS adapters, NIST selection, DeepPrint experimental integration, and Colab conversion remain owned by later roadmap phases.

## 15. Risks & Mitigations

- Investigation discovers unsupported upstream assumptions: stop that adapter path with evidence; keep the other backend usable.
- Model downloader/build tools perform hidden network or write outside the project: inspect invocation, constrain environments/local loading, and refuse unsupported offline actions.
- Larger assets exceed initial limits: make limits explicit and bounded, adjust using actual inspected assets, never disable validation globally.
- Readiness overstates science: require fingerprinted sample evidence for `sample_verified`; installation alone supports only `installed`.
- Installed harness verifier ignores nested AC records: supplement its commands with an explicit audit covering all 24 canonical ACs; do not modify installed tools.

## 16. Open Questions & Follow-ups

Implementation must resolve the publisher archive endpoints, NBIS source/build/image conventions, DeepPrint source revision/checkpoint/loading/scoring, worker Python/dependency lock, and supported device/platform combinations. Record findings before encoding adapter-specific calls. These upstream facts remain open; the local component and failure contracts above are decided.

Verify each available backend early, then build out acquisition robustness. At handoff, provide tested commands, resource/evidence paths, retained blockers, and the Phase 3/6 integration inputs. No upstream download, build, checkpoint, or inference was validated while authoring this FDD.

## 17. References

- [PRD](prd.md), [requirements](requirements.yml), and [roadmap](../../phases.md).
- [linkage.md](../../../../linkage.md), sections 2–6 and 13–14, including upstream investigation starting points.
- [Architecture](../../../../ARCHITECTURE.md), [stack](../../../STACK.md), [tooling](../../../TOOLING.md), and [testing](../../../TESTING.md).
- [Operations](../../../OPERATIONS.md), [security](../../../SECURITY.md), [review](../../../CODEREVIEW.md), and [core beliefs](../../../design-docs/core-beliefs.md).

## Implementation Reconciliation

The service input is the existing `AppConfig`, not a separate request model. Catalog entries are validated dictionaries; public results are Pydantic models. Resource/build/environment staging uses unique operation IDs; identity and cache checks use stored fingerprints. DeepPrint downloads a pinned source archive rather than cloning Git, validates inspected Python files, and uses a hash-locked Linux x86-64 CPU worker. Doctor `--verify-sample` requires matching prior evidence without running inference. Backend bootstrap without sample verification does not require a dataset. See [investigation](investigation.md) and [execution](execution.md) for resolved upstream facts and actual checks.
