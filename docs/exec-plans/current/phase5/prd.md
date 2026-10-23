# Phase 5 — NIST Dataset Support - Product Requirements Document

## 1. Overview

Phase 5 is implemented. Its product contract is to enable approved local NIST SD302 enrollment captures through the shared NBIS experiment: inventory, explicit selection, frozen person-disjoint protocol, enrollment, calibration, standalone template-only linkage, private evaluation, and aggregate reporting. The data location is always user supplied through CLI/configuration, never a hardcoded sibling directory. Supporting both FVC and NIST through the same dataset-agnostic workflow is mandatory: switching requires only changing CLI arguments or a configuration-file argument, with no source edits, alternate orchestration, or dataset-specific downstream commands.

## 2. Background & Problem Statement

[Phase 5](../../phases.md) calls for SD302 inventory, documented parsing, selection, and manifest overrides. Phases 1–4 established the NBIS/FVC experiment and its immutable enrollment, calibration, standalone attack, and private evaluation boundaries. Before Phase 5, production preparation/partitioning enforced FVC smoke mode. The implemented adapter boundary and generic main allocation now add NIST while preserving those contracts; configuration fields alone were never evidence of support.

The approved acquisition is complete: participant metadata, errata, and subsets a–i passed the supplied archive hashes. Original archives remain outside the repository and unchanged; b/d were separately extracted with verified local import and used in genuine NBIS integration. Download completion alone was not parser or experiment evidence. [execution.md](execution.md) records the actual inventory, 40-person validation cohort, independent package linkage, platform and limitations. That validation cohort is not a default product size or a full-release count.

This reconciliation updates [linkage.md](../../../../linkage.md), particularly sections 3–8 and 11–14, to reflect the implemented contracts and accepted prior-phase decisions. Current CLI examples use NBIS, finalized analysis packages, versioned outputs, private ID entropy, success-only caching and strict readback. Future DeepPrint integration, generalized recovery and Colab remain labeled roadmap work. Capture semantics are verified against [NIST TN 2007, sections 5.1 and 5.3](https://nvlpubs.nist.gov/nistpubs/TechnicalNotes/NIST.TN.2007.pdf), local archive structure, and supplied errata before implementing parser rules.

## 3. Goals & Non-Goals

### Goals

- Make both FVC and NIST interchangeable inputs to the same workflow through CLI/configuration alone. Confine source-specific parsing, metadata, eligibility rules, and defaults to dataset adapters; keep shared processing dataset agnostic.
- Make local SD302 input portable through explicit parameters and configuration.
- Inventory supported single-finger enrollment captures, expose exclusions and ambiguity, and allow validated CSV selection.
- Extend the existing scientific pipeline to person-level splits with genuine NBIS integration evidence.
- Preserve source data, calibration isolation, attacker separation, and honest failure accounting.

### Non-Goals

- Restricted downloads, approval requests, automatic acceptance of terms, or dependence on acquisition helper scripts.
- Whole-release extraction, resampling, or support for latent prints, palms, slap composites, unprocessed photographs, challenger imagery, or EBTS transactions.
- Invented segmentation, training, reconstruction, multi-finger fusion, DeepPrint production integration, or backend comparison.
- A website, Colab delivery, general interrupted-stage repair, or new native macOS/GPU support claims.

## 4. Users & Use Cases

- Approved researcher: prepare a selected local subset, inspect capture coverage, choose a finger/device protocol, and run NBIS without editing application code or using a prescribed filesystem layout.
- Researcher resolving ambiguity: supply explicit capture metadata and A/B choices through a validated CSV manifest, with provenance and actionable rejection reasons.
- Reviewer: reproduce the frozen scientific selection, audit person separation and original denominators, and run the exported linker without raw data or truth.

## 5. UX / UI Requirements

Use existing CLI concepts: `--dataset nist-sd302`, `--nist-root` (existing `--dataset-root` alias), YAML `dataset.root`, `--manifest`, `--a-device`, and `--b-device`. CLI values override YAML. Save resolved configuration before work begins. Inspection describes available selections before enrollment; errors distinguish missing/extracted input, unsupported captures, ambiguous metadata, and insufficient eligible people.

Document preparation and NBIS commands using placeholder paths or caller-supplied variables. Explain that a directory containing ZIP files is not an extracted image root. Document safe preparation into a separate destination and read-only container mounts; do not require every subset. The NIST example offers an executable NBIS-only route; `run --backend deepprint|all` remains unsupported until Phase 6. Stage commands use returned run/analysis/evaluation paths. The original run-level enrollment export remains uncalibrated; standalone link uses the separately finalized analysis package.

## 6. Functional Requirements
Requirements are found in requirements.yml

## 7. Acceptance Criteria (Testable)
Requirements are found in requirements.yml

## 8. Non-Functional Requirements

Source archives and extracted originals remain unchanged. Inventory is deterministic for unchanged input, records hashes/provenance, and confines paths to approved local roots. Images, metadata, templates, runs, and signed URLs stay out of version control; attack packages and aggregate reports omit source paths/identities and truth. Honor the accepted NIST terms and publication acknowledgment.

Avoid decoding unrelated subsets or loading the full release into memory; process supported images incrementally and reuse bounded matching. Record actual timings/hardware, with no new numerical performance target. Offline execution performs no network access once local tools/data are available. No service or neural dependency is added to the base environment.

## 9. Data, Interfaces & Dependencies

Extend the existing `AppConfig`, canonical capture/inventory models, preparation, frozen protocol, and stage services rather than introducing a parallel experiment. Retain dataset-qualified person/finger/sample identities, physical finger correspondence, documented device/capture distinctions, nullable encounter metadata, DPI, image dimensions, source hash, and metadata provenance. Keep those fields private to legitimate preparation/evaluation.

Automatic enrollment selection initially covers supported captures in subsets b/d. The adapter consumes extracted images; documenting safe selective preparation bridges the downloaded ZIPs to that interface. CSV overrides resolve paths relative to an explicit root, or a documented manifest-relative base when root is omitted. They cannot bypass safety, single-finger eligibility, identity consistency, or distinct-capture checks. The FDD defines the implemented CSV columns and pair-reference representation. `dataset.inventory_scope` records root-wide versus manifest-only input; reports separate inventory, manifest and actual frozen enrollment scope. Enrollment uses publisher-provided 500 DPI grayscale images; other DPI representations cannot serve as independent impressions.

Use local counts rather than published full-release totals. Preserve supplied notices, checksum evidence, and errata provenance; participant demographics are not needed for linkage. Main allocation uses schema 2 / `group-main-v1`; retain schema-1 FVC readback and original export bytes. Scientific cohort choices use public seeds, while opaque IDs/names/order use private entropy. Cache only validated successful extractions and preserve failures in their original intended cohorts. Source-dependent readback follows adapter capabilities: NIST main workflow validates snapshots; FVC retains established raw-independent completed-workflow readback. General interrupted-stage retry/repair is not implemented. Service interfaces remain callable from Python for Phase 8.

## 10. Repository & Platform Considerations

Follow [architecture](../../../../ARCHITECTURE.md), [stack](../../../STACK.md), [tooling](../../../TOOLING.md), [testing](../../../TESTING.md), [security](../../../SECURITY.md), [operations](../../../OPERATIONS.md), and [review](../../../CODEREVIEW.md). Use Python 3.11, existing Typer/Pydantic models, and repository-local work-item tracking per [issue tracking](../../../ISSUE_TRACKING.md).

Linux CPU/container execution is the established NBIS route. Record the platform actually tested, including emulation. Preserve FVC smoke selection and existing export/calibration/linkage contracts. Production DeepPrint remains deferred even though its feasibility worker and configuration already exist.

## 11. Feature Flagging, Rollout & Migration

No feature flags present in this work item

## 12. Telemetry & Success Metrics

Local evidence only: inventory and exclusion counts, eligible people/fingers, selected device/capture/DPI distributions, realized cohorts and mate prevalence, enrollment coverage, calibration support/resolution, search outcomes, and report/timing artifacts. Distinguish NIST person counts from FVC finger counts.

Success is an auditable genuine NBIS/NIST experiment through isolated linkage and private evaluation, with coherent denominators and documented limitations. The completed execution record is evidence of this acceptance; this documentation pass does not rerun experiments or create new research results. Perfect accuracy or a particular threshold is not acceptance. Empirical zero errors do not establish population error guarantees; no hosted telemetry is needed.

## 13. Risks & Mitigations

- Archive-only input and storage cost: document safe selected-subset preparation outside the repository, preserve archives, and reject an unprepared root clearly.
- Ambiguous capture identity or duplicate representations: validate documented metadata, distinguish physical acquisitions from DPI variants/segments, and reject unsupported pairings.
- Person leakage: group all fingers of a person together and test separation with multiple fingers per synthetic person.
- Poor coverage or enrollment failures: freeze intended cohorts first, report exclusions/failures, and never tune selection or thresholds on test matching outcomes.
- Hidden source leakage: retain export allowlists and demonstrate linkage with only the package and compatible tools.
- Parser and scientific scope creep: begin with b/d enrollment imagery, require provenance for overrides, and defer additional distributions to later work.

## 14. Open Questions & Assumptions

### Open Questions

No blocking Phase 5 product questions remain. The FDD and implementation now define parser/manifest contracts, safe preparation, deterministic integer allocation, acquisition identity and compatible protocol readers. The validation protocol was predeclared before scoring and executed on approved data. Production DeepPrint (Phase 6), broader reproducibility/recovery/provenance hardening (Phase 7), and Colab (Phase 8) are separate work; current per-pair BOZORTH3 scoring must not be described as implemented batching.

### Assumptions

- The authoritative roadmap is `docs/exec-plans/phases.md`; this work item remains Phase 5 and retains its existing 11 requirements / 31 verified acceptance criteria.
- Approved local data is available, but its location is not an application default. Users may relocate it or use different read-only mounts.
- Default NIST protocol uses one known finger position per person (right index), 30% calibration people, 70% test people, and 60/20/20 overlap/A-only/B-only within each split. Record rounding and realized counts; fail rather than silently empty required groups or reuse test people.
- Device pairing is explicit or resolved deterministically and recorded after inventory. Distinct devices alone do not establish separate sessions; same-device selection requires two actual distinct eligible captures.
- Genuine integration used a manageable, predeclared 40-person cohort on the supported Linux NBIS CPU route; whole-release enrollment was unnecessary. The code supports other valid configured cohort sizes. Native macOS and accelerators remain untested; repeated runs of the same cohort are not independent replication.

## 15. QA Plan

Parameterize the same workflow contract tests over FVC and NIST adapters, using identical public commands/services and changing only input configuration. Verify documented examples switch with a single `--config` value and no code edits. Review shared stages for dataset-name branches or source-filename parsing.

Use offline synthetic metadata and generated non-biometric images for documented parser patterns, unsupported/ambiguous captures, unsafe paths, conflicting identity/DPI, duplicate hashes/acquisitions, relocated roots, CSV overrides, and CLI/YAML precedence. Test person-group separation with multiple fingers, deterministic selection and rounding, insufficient populations, and device constraints. Keep original FVC protocol/readback regression coverage.

Run a genuine opt-in NIST inventory and NBIS workflow on approved local data with networking disabled and read-only source mounts. Verify unchanged input hashes, frozen cohorts, calibration-only fitting, failure-aware counts, aggregate outputs, and linkage from a copied package without raw data/truth access. Record actual counts, versions, commands, platform, exclusions, failures, and limitations in a local-data-safe execution record. Do not commit real filenames, participant metadata, images, or templates as fixtures.

Implementation passed repository lint, formatting, typing, 231 offline tests, build, scientific/privacy review and genuine dual-dataset isolation; detailed evidence remains in execution.md. This reanalysis verifies documentation/requirement consistency against code and retained phase records, then runs requirements capture, structure validation and PRD validation. It preserves historical verified statuses/proofs and does not substitute documentation checks for fresh implementation testing.

## 16. Definition of Done

- [x] PRD scope, boundaries, assumptions, and verification expectations documented.
- [x] Canonical requirements captured and structurally validated; verified statuses and implementation proofs preserved.
- [x] PRD validation passes.
- [x] Implementation acceptance criteria and genuine NBIS/NIST evidence completed; see [execution.md](execution.md).
- [x] Reconciled the specification/PRD with current code and Phase 1–5 decisions without adding unimplemented Phase 5 scope.
