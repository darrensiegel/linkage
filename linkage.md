# Fingerprint Template Linkage Experiment — Implementation Specification

**Owner:** Darren Siegel (dmsiegel), CMU 17-733 solo project  
**Specification date:** October 18, 2026; reconciled through Phase 6 on October 22, 2026  
**Deliverable:** A local Python research CLI provides the implementation foundation. The final experiment will run in Google Colab in [roadmap Phase 8](docs/exec-plans/phases.md), reusing these services and preserving data restrictions. No website, training, or reconstruction.

**Current scope:** Phases 1–6 implement shared NBIS/DeepPrint workflows on FVC and approved local SD302, with separate calibration and explicit paired comparisons. Genuine neural outcomes were weak and are retained in the [Phase 6 execution record](docs/exec-plans/current/phase6/execution.md). General recovery/handoff is Phase 7. Current behavior below is grounded in [architecture](ARCHITECTURE.md), [stack](docs/STACK.md), and the [Phase 2](docs/exec-plans/current/phase2/execution.md), [Phase 3](docs/exec-plans/current/phase3/execution.md), [Phase 4](docs/exec-plans/current/phase4/execution.md), and [Phase 5](docs/exec-plans/current/phase5/execution.md) records. Remaining roadmap goals are labeled explicitly; recorded validation is not a claim of new upstream availability or platform support.

## 1. Purpose and research boundary

Demonstrate whether an attacker with compatible fingerprint templates from two simulated breached enrollment databases can link anonymous sensitive-service records to fictional identities, without fingerprint images or reconstruction at attack time.

Database A contains fictional names and templates. Database B contains opaque record IDs, fictional sensitive-service membership, and independently generated templates. Some physical-finger identities occur in both databases; some occur in only one. Overlapping records use different genuine impressions of the same finger. NIST supplies person-level split groups; FVC supplies finger identities with unknown person identity, so FVC results must not be stated as counts of people.

Implement two backends:

1. **NBIS:** MINDTCT extracts traditional minutiae templates; BOZORTH3 compares them. NBIS is native C software, not a pretrained neural encoder.
2. **DeepPrint reimplementation:** a frozen, downloaded pretrained neural encoder produces vectors; use the matching and preprocessing conventions verified in that release.

Both backends are implementation goals, but one working backend constitutes the minimum scientific demonstration. Keep failures isolated so NBIS can run if the neural environment is unavailable, and vice versa. Do not train a model from scratch to conceal missing pretrained assets. Never generate random embeddings as a fallback.

The result concerns linkage under stated compatibility assumptions. It does not establish universal cross-vendor interoperability, noninvertibility, a physical scanner bypass, or the legal coverage of any particular system. The broader project examines Pennsylvania HB 78; this software must report empirical results without automatically declaring a legal conclusion. Reconstruction, additional biometrics, ANN indexing, and multi-finger fusion are outside the initial implementation.

## 2. Upstream resources and verification requirements

These are upstream reference locations, not a claim that every endpoint is currently available. Phase 2 inspected/pinned assets and verified real FVC samples through NBIS and the DeepPrint worker; Phases 3–5 verified production NBIS workflows; Phase 6 verified production DeepPrint and common-protocol comparisons. Keep exact pins/hashes in `src/fplink/resource_definitions.json` and local resource catalogs; use the execution records for tested scope. Reverify changed upstream assets instead of treating this document as a fresh network check.

| Resource | Starting URL | Required handling |
|---|---|---|
| FVC2002 public development samples | http://bias.csr.unibo.it/fvc2002/download.asp | Default to **DB1_B**, not the larger licensed A partition. Implement automatic retrieval when missing. |
| FVC link index | https://github.com/robertvazan/fingerprint-datasets#fvc2002-db1-b | Locate the publisher's download URL; do not treat the index's license as a license for datasets. |
| NIST SD302 | https://www.nist.gov/itl/iad/btg/nist-special-database-302 | User obtains approval and downloads separately. Never automate access requests or fetch restricted data. |
| SD302 naming/capture guide | https://nvlpubs.nist.gov/nistpubs/TechnicalNotes/NIST.TN.2007.pdf | Implement and test documented filename parsing and capture selection. |
| NBIS official distribution | https://www.nist.gov/services-resources/software/nist-biometric-image-software-nbis | Resolve the official release archive and build from source locally. Official page identifies release 5.0.0. |
| NBIS manual | https://www.nist.gov/publications/users-guide-nist-biometric-image-software-nbis | Verify image input, conversion, coordinate, and command conventions against the downloaded version. |
| DeepPrint reimplementation | https://github.com/tim-rohwedder/fixed-length-fingerprint-extractors | Use the authors' loading and embedding-extraction examples; pin commit. This is a reimplementation, not the original MSU checkpoint. |
| Linked pretrained model folder | https://drive.google.com/drive/folders/1vV2skXApZMhqWTlF2j_qgXDxRYan5U1f | README links a 512-size model folder named `DeepPrint_TexMinu_512`. Inspect actual architecture/config/checkpoint; do not infer output shape from the folder name alone. |

Do not invent commit hashes, expected checksums, weight filenames, Python API names, NBIS build flags, or working mirror URLs. Resolve them during implementation and save a resource lock file. If a publisher is down, fail with a clear message and support a local archive override. A failed download must never silently change datasets.

## 3. Architecture and installation

Use Python 3.11 and the repository uv lock. Base runtime dependencies are Typer, Pydantic, PyYAML, Pillow, and Matplotlib (with transitive NumPy); pandas and scikit-learn are not required. Use pytest/Hypothesis for scientific invariants and adapter tests, Ruff and ty for static checks, and uv_build for packaging. Neural dependencies remain in the isolated worker environment. NBIS requires no GPU.

Implemented module boundaries (supporting modules omitted):

```text
pyproject.toml
README.md
configs/fvc-smoke.yaml
configs/nist-main.yaml
src/fplink/
  cli.py
  config.py
  resources.py
  datasets/{adapters,contracts,preparation,fvc,nist,manifest}.py
  datasets/{nist_manifest,nist_selection,local_import,context}.py
  backends/{base,nbis,deepprint}.py
  workers/deepprint_worker.py
  protocol/{partition,selection,enrollment,calibration,linkage,evaluation}.py
  protocol/{search,export,attack,stages}.py
  experiment.py
  artifacts.py
  reporting.py
tests/
```

Expose console command `fplink`. Default workspace: `./work`. Keep `downloads/`, `tools/`, `environments/`, `cache/`, and `runs/` beneath it. No global pip installs, sudo, or modification of the user's source datasets. Ignore data, templates, weights, and runs in git.

Target Linux x86-64 first, including a documented container path for NBIS if needed. Detect macOS/Apple Silicon and explain unsupported components precisely. Do not promise native portability before testing. CUDA is optional; CPU neural inference should work if supported upstream. MPS support is optional and must be tested explicitly. Never claim hardware support based only on PyTorch availability.

Both datasets MUST use the same public commands, Python services, and orchestrator; switching requires only CLI/configuration arguments, with no source edits or alternate pipeline scripts. Dataset-name dispatch and source parsing, defaults, eligibility/pairing, source verification, and descriptions belong in adapters. Shared allocation, enrollment, extraction/cache, calibration, export, linkage, evaluation, reporting and publication consume canonical captures/groups, declared capabilities, explicit protocol settings, schema versions and frozen context. Legacy readers normalize older artifacts without creating a second workflow.

Production backends use canonical capture/template inputs and shared publication/search services, with registry-owned dispatch. NBIS keeps its typed extraction boundary:

```python
class Backend:
    def fingerprint(self) -> dict: ...  # code/weights/preprocessing versions
    def extract(self, sample: CaptureInput, output_dir: Path) -> ExtractionResult: ...
    def score_matrix(
        self,
        probes: list[TemplateRef],
        gallery: list[TemplateRef],
        output_path: Path,
        *,
        workers: int = 1,
    ) -> ScoreMatrixResult: ...
```

The attack-facing scorer accepts template references only, never image paths or ground-truth IDs. Standardize all backend scores as **higher = more similar**, and record the original metric and any transformation. Score scales differ across backends and need separate thresholds.

## 4. CLI contract

Production commands support **NBIS and isolated DeepPrint CPU** on FVC and approved local NIST. `run --backend all` freezes one protocol and calibrates each backend independently. Staged commands select one backend; `compare` binds selected analyses. See the Phase 6 FDD/execution record for schemas and paired support.

```bash
# Resource setup and public FVC inventory.
fplink bootstrap --backend nbis --work-dir ./work
fplink doctor --backend all --work-dir ./work
fplink datasets fetch --dataset fvc2002-db1-b --work-dir ./work
fplink datasets inspect --dataset fvc2002-db1-b --work-dir ./work

# Caller-owned complete configurations: only one argument value changes.
fplink run --backend nbis --config "$FVC_CONFIG"
fplink run --backend nbis --config "$NIST_CONFIG"

# Approved NIST import is explicit, local and separate from experiment execution.
fplink datasets unpack-local --archive "$SD302_ARCHIVES/sd302b.zip" \
  --output "$SD302_EXTRACTED/b" --max-expanded-bytes 8589934592
fplink datasets unpack-local --archive "$SD302_ARCHIVES/sd302d.zip" \
  --output "$SD302_EXTRACTED/d" --max-expanded-bytes 1073741824
fplink datasets inspect --dataset nist-sd302 --nist-root "$SD302_EXTRACTED" \
  --errata "$SD302_ERRATA" --offline

# Explicit stages use the run/analysis/package paths returned by earlier stages.
fplink prepare --config "$NIST_CONFIG" --nist-root "$SD302_EXTRACTED"
fplink extract --run-dir "$RUN_DIR" --backend nbis --offline
fplink calibrate --run-dir "$RUN_DIR" --backend nbis --offline
# Set ANALYSIS_DIR and ATTACK_DIR from calibrate's output.
fplink link --attack-dir "$ATTACK_DIR" --output "$LINK_OUTPUT" \
  --nbis-bin-dir "$NBIS_BIN" --offline
fplink evaluate --run-dir "$RUN_DIR" --analysis-dir "$ANALYSIS_DIR" \
  --predictions "$LINK_OUTPUT"
# Set EVALUATION_DIR from evaluate's output.
fplink report --run-dir "$RUN_DIR" --analysis-dir "$ANALYSIS_DIR" \
  --evaluation-dir "$EVALUATION_DIR"
```

Variables are caller supplied; YAML does not expand shell environment variables. CLI values override YAML. Relative paths resolve from the invocation directory. Save resolved configuration before work begins. `--nist-root` and `--dataset-root` are aliases; conflicting explicit roots fail. FVC also accepts `--archive`/`--fvc-url`; NBIS accepts local tool/source overrides; DeepPrint resource setup accepts `--checkpoint`/`--source-dir`. NIST supports `--manifest`, `--errata`, `--a-device`, `--b-device`, and YAML finger/capture filters. Missing NIST input is an error, never an invitation to fetch restricted data or substitute FVC.

Runtime/config controls include offline, resume, workers and device. Backend/device capability checks still apply: recognizing a device value does not establish support. Choose explicit existing analysis/evaluation paths when multiple outputs exist. Resource bootstrap may allow explicit partial backend installation; an incomplete scientific run/enrollment still exits nonzero and never becomes complete through `allow_partial`.

## 5. Resource bootstrapping

### 5.1 Common behavior

Use atomic `.part` downloads, timeouts, bounded retries, archive validation, and safe extraction that rejects traversal and unsafe links. Detect HTML error/login pages masquerading as archives/checkpoints. Preserve publisher license/notice files. Record source URL, retrieval time, SHA-256, versions, build commands, patches, and local paths in `resources.lock.json`. A newly computed hash is provenance, not proof of authenticity; verify publisher hashes when available. No secrets or signed access URLs in reports.

`bootstrap` may prepare requested public backend assets; a production `run` may prepare the requested verified public backend assets and fetch public FVC when missing. DeepPrint inference remains in its isolated locked environment. Subsequent validated caches must be reused. `--offline` prohibits every network operation and names missing assets. Do not accept click-through restricted access terms or bypass login gates automatically; provide explicit manual import instructions when encountered.

### 5.2 FVC downloader

Ship a resource definition for the official FVC2002 DB1_B archive after verifying its URL. It contains 10 distinct fingers and eight impressions each (80 images); this is a smoke-test dataset, not 100 people. Try HTTPS if the publisher supports it. If only HTTP works, record that fact and the retrieved hash. Do not use arbitrary mirrors. Permit an explicit `--fvc-url` override and document provenance. Do not assume a currently unavailable old URL is working.

Validate filenames, expected finger/impression counts, readable grayscale images, and metadata. Never mix DB1/DB2/DB3 as if their local IDs establish correspondence. DB4 is synthetic and is not the default. If automatic download is blocked by publisher availability, return an actionable error and retain a tested local-archive import path.

### 5.3 NBIS bootstrap

Download official source, inspect its installation instructions, detect C compiler/make/dependencies, and build into `work/tools/nbis/<version-platform>/`. Save the log. Avoid system package installation; list missing prerequisites instead. Verify `mindtct`, `bozorth3`, and any chosen image conversion tools exist and execute. Support a prebuilt local bin directory. A container recipe is acceptable as a documented fallback, with read-only dataset mounts and persistent output.

MINDTCT creates minutiae templates; BOZORTH3 produces similarity scores. Follow the downloaded manuals for `.xyt` coordinate conventions and consistent use of any `-m1` options. Do not mix conventions. Convert images using a documented NBIS-compatible lossless route; do not assume every NBIS build accepts PNG/TIFF. Never introduce lossy JPEG or treat a raw pixel buffer as WSQ.

### 5.4 DeepPrint bootstrap

Retrieve upstream source at a verified pinned revision into the workspace; the existing pinned archive/import route is sufficient and does not require a Git checkout. Fetch the linked pretrained files using a suitable downloader (for example `gdown` for a public Drive folder), validating contents and rejecting quota/login error pages. Support manual checkpoint import when the public host is unavailable. Do not invent a matching checkpoint or substitute ImageNet weights.

Read the upstream extraction notebook and model setup code to resolve checkpoint keys, model variant, loading procedure, crop/resize, contrast processing, and normalization. Save those choices. Use a separate worker virtual environment if upstream packages conflict with the CLI environment; exchange a JSON job file plus NumPy/filesystem artifacts. Load trusted project-selected checkpoints only, with restricted weight loading where compatible; never load arbitrary dataset-provided pickle files.

Disable training augmentation, call `eval()`, use inference mode, and pin preprocessing. Confirm the actual embedding dimension, dtype, finiteness, and normalization on a sample. Use the upstream scoring convention; if unit-normalized cosine is appropriate, save normalization explicitly. Assert against zero-norm vectors. Do not silently resize/crop every dataset with an invented generic transformation. Record any adaptation needed for NIST capture geometry. State that inference on the selected NIST distribution is an evaluation question.

The Phase 2 worker verified genuine FVC CPU inference with the pinned checkpoint: two 256-component normalized branches are concatenated into 512 float32 components without final renormalization, then scored by dot product. Phase 6 implements bounded production batches, recorded NIST geometry adaptation and backend comparison; do not replace the verified upstream convention with generic cosine by assumption. See the [investigation](docs/exec-plans/current/phase2/investigation.md) and hash-locked worker definitions.

## 6. Dataset adapters and canonical manifest

Produce one canonical record per validated **single-finger image representation**. `impression_id` identifies the physical acquisition; alternate DPI/format representations must never count as independent A/B impressions. Canonical fields:

```text
sample_id, dataset_id, subject_id|null, finger_position|null, finger_id,
subject_group_id, impression_id, device_id, encounter_id|null, capture_type,
relative_path, source_sha256, width, height, dpi, metadata_provenance
```

`finger_id` means a physical finger, not a person. `subject_group_id` is the split unit: person ID for NIST, dataset-qualified finger ID for FVC when person identity is unavailable. Never claim FVC finger counts are person counts. Identity-bearing sample/finger/person/group IDs must be dataset-qualified. Device/impression/encounter labels are interpreted within their documented capture namespace, preserving legacy FVC impression tokens. A missing person ID remains null; do not infer one.

FVC filenames commonly encode finger and impression IDs as `<finger>_<impression>`. Verify archive naming; store DB-specific DPI explicitly. For DB1_B expect 500 DPI, verified against publisher documentation.

For NIST, recursively inspect the user-provided **extracted** root, including arbitrary wrapper directories. Phase 5 supports b baseline U/V rolled and R/S publisher-provided slap segments, and d auxiliary flat K/L/M/P plain imagery. Enrollment uses existing 8-bit grayscale 500 DPI PNGs; 1000 DPI variants may be inventoried but are ineligible. No resampling or segmentation is implemented. Exclude latent imagery, palms (including palm-derived segments), original slap composites, unprocessed photographs, challenger imagery and EBTS. Unknown patterns stay rejected/ambiguous rather than being guessed. Validate filename/path/DPI consistency, full image readability, checksums, unique IDs and contained references; preserve source files and notices.

Documented naming and synthetic parser fixtures follow TN 2007 and the inspected local layouts. Acquisition keys distinguish person/finger/device/source capture and documented encounter, excluding DPI/representation. Unknown encounters remain null; device differences do not establish sessions. Known R segmented-thumb ambiguity is conservatively excluded unless an explicit manifest supplies a supported correction backed by the supplied errata. Preserve errata privately; do not infer corrections from scores.

ZIP-only roots produce preparation instructions. `datasets unpack-local` writes a fresh `content/` tree and import receipt outside the archive directory, with traversal/link/conflict checks and optional `--expected-sha256`. Default expansion remains 4 GiB; the approved b archive needs an explicitly higher budget. Unpack selected archives separately; a complete release is unnecessary. No paths or download tokens are built into the application.

Select two independent compatible captures of the same physical finger. Apply requested finger/capture/device filters, then honor explicit CSV pairs or resolve a deterministic global ordered device pair by eligible-person coverage and lexicographic ties. Record actual pairing and exclusions before enrollment. Same-device pairing requires genuinely distinct acquisitions, not DPI variants. Cross-device claims require selected devices to differ; separate-session claims require independent evidence. Every eligible person needs a valid pair before overlap/A-only/B-only assignment, preventing membership-dependent population selection.

The CSV override uses all canonical Capture headers with JSON-string metadata provenance and optional `pair_id,side` columns. Each explicit pair has one `a` and one `b` row, matching person/finger and distinct acquisitions/hashes; it is honored or rejected without replacement. Validate assertions against local images and publisher evidence. Ambiguous/renamed paths require documented source/acquisition/identity/DPI evidence, known supported devices and supported b/d category provenance. Encounter assertions require evidence. Overrides cannot bypass category or path safety. See the [exact contract](docs/exec-plans/current/phase5/fdd.md#6-data-model--storage).

With an explicit root, the manifest allowlists candidates while retaining root-wide inventory diagnostics. Without a root, use the manifest parent as base and inventory referenced images only; persist the resolved `dataset.inventory_scope`. Neither mode permits escaping references. Reports distinguish inventory scope, manifest candidates and actual frozen enrollment distributions. Count people/fingers/captures from local input, never hardcode full-release totals. Resampling from known DPI is a possible later extension requiring its own documented recipe and cache fingerprint, not current Phase 5 behavior.

## 7. Experimental protocol and partitions

### 7.1 Freeze protocol before extraction

Seed scientific cohort/capture shuffles and save a backend-independent `protocol.json`. Opaque IDs, fictional names, template names and side order use separate private entropy, never the public scientific seed. Split **people** into calibration/test for NIST; all fingers of one person stay together. Default select one right-index finger per person, with explicit exclusions if unavailable. FVC uses one identity per finger and cannot support person-level claims. Never randomly split image files across calibration/test.

NIST main defaults: 30% calibration people, 70% test people. Independently within each split, allocate eligible identities to **60% overlap, 20% A-only, 20% B-only**. These fractions refer to the union of identities, not the fraction of each database. Then A has 80% of union identities; B has 80%; 75% of B probes have a mate. Allocate integer sizes by Hamilton largest remainders (calibration wins split ties; overlap/A-only/B-only order wins membership ties). Report realized counts and prevalence; the 75% mate fraction is idealized and need not hold after rounding. Reject empty required groups rather than silently rebalancing. Within each identity, select distinct captures for A and B; no duplicate source hash across enrollments.

For FVC smoke mode, use deterministic 4 calibration fingers / 6 test fingers, with calibration groups 2 overlap + 1 A-only + 1 B-only, and test groups 4 overlap + 1 A-only + 1 B-only. Mark every metric exploratory: these counts cannot support low-error claims. If fewer eligible identities exist, fail or require an explicit custom protocol, not silent test reuse.

Main protocols use schema 2 / `group-main-v1`; FVC retains schema 1 / `fvc-smoke-v1` compatibility. Versions select readers/semantics, not separate experiment pipelines. Freeze selected captures and intended membership before extraction; source failures never cause a new cohort to be silently chosen.

### 7.2 Database construction and attacker separation

Generate opaque shuffled record IDs and fictional names; never use source subject IDs as names. Both databases use the same backend/version/compatible template space. Attach the fictional service label to B as a scenario context; no actual health or membership claims about dataset contributors.

The original run-level `attack/nbis/` enrollment export is immutable schema 1 and **uncalibrated**. Calibration publishes a separate schema-2 package under the analysis directory; standalone link accepts that finalized package, not the original null-threshold export. The finalized package contains only:

- `a_records.jsonl`: opaque ID, fictional identity, relative template reference;
- `b_records.jsonl`: opaque ID, fictional service label, relative template reference;
- templates named with random opaque IDs;
- score configuration and the already-calibrated threshold.

Exclude dataset filenames, source images, true IDs, matching impression IDs, ground truth, and paths back to the raw dataset. Attack code must work with this directory alone. Keep `truth.jsonl` outside it. Ground truth maps opaque A/B records to split-specific physical-finger IDs and person IDs for evaluation only. Test separation with a run that has no raw-image or truth path available to the linker.

## 8. Extraction, scoring, and calibration

Extraction is a legitimate enrollment stage, before the simulated breach. Cache by source hash + preprocessing fingerprint + backend code/weights hash. Record failures explicitly in the immutable attempt evidence; only successful validated templates enter the reuse cache. Never represent failure as an all-zero valid template. Save errors, elapsed time, template byte size, and backend version.

NBIS: invoke subprocesses with argument arrays, timeouts, checked status, and captured stderr; parse valid `.xyt` rows and flag empty/insufficient outputs. Current production scoring uses bounded worker concurrency and exact per-pair BOZORTH3 calls with explicit ordering/failure records. Gallery/list batching is not implemented or benchmarked; any future optimization must preserve ordering and match independent per-pair scores. Preserve the actual matcher semantics; no cosine on minutiae coordinates.

DeepPrint production stores strictly validated non-pickle float32 512-component NPY templates with compatibility metadata. The isolated worker batches inference; exact dot scoring loads bounded gallery blocks without a dense numeric all-pairs allocation. No ANN needed. Verify score direction, normalization, and vector shape. Do not compare vectors from different encoders directly.

Calibration uses only calibration data. Calculate genuine/impostor pair scores for diagnostics, but choose the primary decision threshold using the **same max-over-gallery search rule as the attack**. Primary target: empirical unknown-probe false-positive identification rate (FPIR) <= 1%, configurable. Select the threshold maximizing correct known-probe identification subject to that constraint, using a deterministic tie rule and candidate thresholds including reject-all. If no nontrivial threshold is supported, report it; do not force acceptance. Save calibration counts, achieved rate, and resolution (one unknown probe = 1/n change). With tiny FVC data, a zero observed error is not evidence of 1% performance. Thresholds must never be selected on test identities.

Provide an explicit fixed-threshold mode for sensitivity work and a test-set threshold-sweep plot labelled **descriptive only, not threshold selection**. Optional runner-up margin rules are off by default and must be calibrated separately if introduced.

## 9. Linkage algorithm

For every B probe, score against all A gallery templates, choose the highest score, then accept if `score >= threshold`. Otherwise reject. Rank ties use a stable opaque-ID ordering, with tie counts reported. Do not force a one-to-one global assignment: that would introduce an additional assumption. Evaluate rank of the true mate separately when it exists.

Output:

```text
b_record_id, predicted_a_record_id|null, best_score, runner_up_score|null,
threshold, accepted, scoring_status, best_tie_count
```

Threshold/score fields may be null when unavailable; a reject-all decision is explicitly tagged in the package/summary policy, not serialized as NaN/infinity or confused with an uncalibrated export. Do not include truth in predictions. A no-mate probe still has a nearest neighbor; the rejection threshold is necessary. For zero/one gallery candidate, handle runner-up and rank fields explicitly. Corrupted templates cause a visible failed/incomplete status, not an invented negative match.

## 10. Evaluation and scientific reporting

Report raw counts and denominators, not only percentages:

- **Known-probe correct accepted linkage:** correct accepted / B probes with a mate.
- **Known-probe wrong accepted linkage:** wrong accepted / B probes with a mate.
- **Known-probe rejection:** rejected / B probes with a mate. These three sum to one for scorable known probes.
- **Unknown-probe FPIR:** accepted / B probes without a mate.
- **Accepted-link precision:** correct accepted / all accepted links; undefined when none accepted.
- **Rank-1 identification:** true mate ranked first / scorable known probes, before thresholding.
- **Pairwise FMR/FNMR:** auxiliary verification measures, clearly distinguished from search FPIR.
- Extraction/enrollment failures, scoring failures, eligible identities, and excluded samples by reason.

Provide conditional results on scorable records and end-to-end outcomes retaining failures in original denominators. Freeze intended cohorts before extraction; if A enrollment fails, retain that target as a failed enrollment outcome rather than quietly relabel it A-only/B-only. A cross-backend paired comparison uses the common successful cohort, but also reports each backend's coverage and original-cohort results. Never silently compare different populations.

Save extraction time, matching-only time, total attack time including loading/search, throughput, and actual template sizes. Separate bootstrap/download from enrollment and attack. Identify hardware, batch size, threads, and whether embeddings used a GPU. Synchronize GPU timing. Show quality/accuracy before discussing speed. At matched error targets, report both achieved errors and throughput; no comparing raw score thresholds across backends.

Report the tiny FVC sample limitation prominently. For NIST, optional seeded protocol repetitions and person-level bootstrap intervals can measure uncertainty; repeated use of the same people is not independent replication. Pair scores sharing fingers are dependent. Avoid claiming extremely small error probabilities from a small sample or treating all impostor pairs as independent trials.

## 11. Artifacts and reproducibility

Current NBIS runs publish immutable/versioned artifacts in the implemented layout (IDs below are placeholders):

```text
RUN/
  config.resolved.yaml, resources.lock.json
  inventory.csv, rejected_samples.csv, protocol.json, run.json
  enrollment.started.json, enrollment.nbis.json, workflow.json
  private/
    source.json, truth.jsonl, enrollment_manifest.jsonl
    source-evidence/errata.txt                 # when supplied
    enrollment/nbis/ATTEMPT/
      backend.json, results.jsonl, failures.jsonl, timings.json
      calibration/..., diagnostics/...
  attack/nbis/...                             # original uncalibrated export
  experiments/nbis/ANALYSIS/
    request.json
    calibration/{input.json,decision.json,scores.csv,...}
    attack/nbis/...                           # finalized package
    links/RESULT/{predictions.csv,scores.csv,summary.json,failures.jsonl,...}
    evaluations/EVALUATION/{metrics.json,private_outcomes.jsonl,descriptive_sweep.json,...}
    reports/REPORT/{report.md,metrics.json,rendering.json,plots/...,manifest.json}
```

Standalone link output may instead be any fresh external directory. Stages seal hashes/receipts and return exact paths; `report.md` and plots are versioned report artifacts, not flat files at run root. Root-level inventory/protocol/config and evaluation per-record outcomes remain private run data even where they are not under `private/`. Failed/blocked stages retain honest status/diagnostics; absence of a completed stage is not success. DeepPrint adds separate enrollment/attack/experiment paths, schema-2 neural enrollment results and schema-3 uncalibrated/finalized packages. New workflows use `workflows/ID`; paired comparisons use `comparisons/ID` with private support/outcomes and aggregate metrics/report, preserving old workflow.json. See the Phase 6 FDD for actual contracts.

Keep image paths and identifying source metadata out of public reports and attack packages. Do not export raw NIST data or templates as redistributable example fixtures. Templates are biometric artifacts too. Preserve local data terms. Reports should include aggregate results, fictional examples if useful, exact protocol, dataset provenance, thresholds, exclusions, and limitations. Do not call the attack package anonymized or safe to publish merely because image files are absent.

Resume currently means strict compatible readback, not recovery/retry of interrupted stages. Validate config, artifacts, resources and stage fingerprints; use a new run for changed inputs or incomplete publication, retaining success-only cache reuse. Initial enrollment validates frozen metadata and records changed images as failed slots. Strict extraction readback validates source snapshots. NIST main workflow readback also requires its source snapshot; FVC preserves its established raw-independent completed-workflow readback through adapter-declared lifecycle capability. Post-enrollment calibration/linkage/evaluation need no raw images. Never overwrite completed results silently.

Record actual package/Python/dependency/backend versions, seeds, recipes and content fingerprints. Git commit provenance is unavailable in this workspace without `.git`; do not invent it. Comprehensive handoff/recovery and provenance hardening remain Phase 7. The current receipts do not imply general interrupted-stage repair or universal relocation support.

## 12. Example configuration

```yaml
dataset:
  name: nist-sd302
  root: /path/to/extracted/sd302
  manifest: null
  errata: null  # or a caller-supplied local ERRATA_SD302.txt
  inventory_scope: root  # manifest-only input resolves this to manifest
  finger_position: right_index  # map to documented NIST code in adapter
  capture_types: [plain, rolled]
  a_device: null
  b_device: null
protocol:
  seed: 733
  calibration_fraction: 0.30
  union_fractions: {overlap: 0.60, a_only: 0.20, b_only: 0.20}
  require_distinct_impressions: true
  forbid_duplicate_hashes: true
  mode: main  # FVC default uses the explicit smoke counts in section 7
backends: [nbis]  # or [deepprint] / [nbis, deepprint]
calibration:
  method: search_fpir
  target_fpir: 0.01
runtime:
  workers: 4
  device: auto
  offline: false
```

Do not interpret an unconstrained device selection as a cross-device experiment. Save the actual device pairing rule chosen after inventory. Cross-sensor protocols should be explicit additional configurations once baseline matching works.

## 13. Tests and acceptance criteria

Prioritize tests that catch incorrect scientific conclusions:

1. Manifest parsing keeps dataset namespaces, subject IDs, finger IDs, and encounters distinct.
2. Person groups do not overlap calibration/test; A/B overlapping fingers use different hashes/impressions.
3. Attack packages contain no ground-truth or image metadata; linker runs independently of raw data.
4. Hand-built score matrices yield known correct links, wrong links, rejections, ties, and unknown FPIR.
5. Calibration has no test access and uses gallery maxima, not pairwise FMR as a search substitute.
6. Failure accounting and zero denominators are correct; no silent success from missing templates.
7. Verified neural-worker branch normalization/concatenation/dot-product scoring is preserved; Phase 6 production scoring must test the actual upstream convention rather than assume cosine.
8. NBIS ordered score matrices map to the right records and agree with independent single-pair calls; any later gallery/list batching requires the same parity evidence.
9. Download cache, safe extraction, resume invalidation, and offline errors work.
10. A real FVC integration smoke test runs end-to-end with downloaded assets; external integration tests are opt-in, never required for ordinary offline unit tests.

Current NBIS acceptance: `fplink run --dataset fvc2002-db1-b --backend nbis` downloads FVC when absent, bootstraps NBIS when absent, creates disjoint calibration/test protocols and fake databases, extracts real templates, performs template-only linkage, and writes honest metrics/report. Phase 6 adds production DeepPrint using genuine pretrained assets, with real dual-dataset/backend workflows and isolated wheel linkage. Its weak genuine outcomes are reported without test tuning; feasibility evidence alone was insufficient. Do not require perfect matching to pass; verify coherent genuine/impostor behavior and investigate poor results without tuning on test identities. NIST runs require approved local extracted input or a manifest-relative base, accurately inventory it, and execute the same shared pipeline with person-level main selection. Approved data has arrived and genuine Phase 5 integration/isolation evidence exists; fixture-only or pending-input acceptance is no longer sufficient to claim this phase complete. Changing datasets must need only arguments/configuration. Preserve the canonical [31 Phase 5 criteria](docs/exec-plans/current/phase5/requirements.yml) and their execution proofs; do not claim perfect accuracy or turn small empirical samples into population guarantees.

## 14. Implementation order and handoff instructions

Follow the [eight-phase roadmap](docs/exec-plans/phases.md) and repository-local work items:

1. Phase 1: application shell/configuration/tooling — implemented.
2. Phase 2: resource acquisition and isolated NBIS/DeepPrint feasibility — implemented.
3. Phase 3: FVC canonical inventory, frozen protocol and NBIS enrollment — implemented.
4. Phase 4: complete calibration/linkage/private evaluation/aggregate reporting — implemented.
5. Phase 5: local SD302, person-grouped main protocol, validated manifests, shared dataset-agnostic pipeline and real dual-dataset evidence — implemented.
6. Phase 6: production DeepPrint integration and compatible frozen-protocol backend comparison — implemented; see its execution record for actual weak neural outcomes and supported platform.
7. Phase 7: reproducibility, operational hardening and research handoff, including remaining provenance/recovery work as explicitly scoped — pending. Scoring optimization is optional and needs separate parity/performance justification.
8. Phase 8: Google Colab experiment execution and shareable aggregate results using validated Python services — pending; restricted biometric inputs/packages are not redistributable notebook examples.

The local Codex agent should proceed with ordinary reversible implementation choices, keep a short progress log, and identify genuine upstream blockers precisely. Do not expand into reconstruction, training, a web interface, or elaborate experiment orchestration before the baseline works. Finish with working commands, tested platforms/backends, pending limitations, and artifact locations. Use the tested CLI/artifact contracts documented above for current behavior; explicitly design/version later extensions rather than reverting to superseded example layouts. Treat scientific safeguards as binding requirements; treat upstream internals as facts to verify in source.

The subsequent [DeepPrint preprocessing investigation](docs/exec-plans/current/deepprint-preprocessing/execution.md) corrects the missing upstream Gabor transform through optional dataset-agnostic configuration, preserving Phase6 grayscale results. Its fresh final rank1 is13/20, but size-matched calibration selects reject-all; it does not establish useful accepted linkage at the target FPIR.

## Extension 3.9: Linkage protection (DeepPrint only)

Implemented as a separate post-baseline `protect-deepprint` step. Preserve the original NBIS minutiae and unprotected DeepPrint analyses, producing a third result set from the same frozen DeepPrint templates. Independently sample private orthogonal 256×256 matrices for each application's texture/minutiae branches. With row-vector convention, protect each branch by `x @ Q`; recover after exposure with `y @ Q.T`.

Compare unprotected, shared-key, independent application-key and exposed-key/recovered linkage. Evaluate legitimate A and B matching by applying each application's key to both retained enrollment and probe captures. Reuse the original branch weight and frozen calibration policy without test tuning; report conditional/original-cohort search metrics, pair FMR/FNMR, coverage and failures. Preserve undefined denominators. Reject-all operating points must not be presented as useful matching or as evidence of protection.

Versioned protected attack schemas 5/6 carry the protection recipe, condition and source package identity while retaining template-only standalone scoring. Secret matrices and private truth never enter these packages. Exposed matrices reside separately in the explicit attacker-compromise directory. Immutable experiment manifests bind packages, links, private matrices, baseline receipt, decision and truth hash. Readback verifies all retained artifacts. A single random-key demonstration supports no alignment resistance, irreversibility or population-security claim.

## Extension 3.10 — GRP-IoM on original DeepPrint embeddings

The `iom-deepprint` experiment consumes original DeepPrint development and test embeddings. Each 256-dimensional branch gets 300 groups of 16 independent standard-Gaussian directions. The argmax index per group is stored as an unsigned byte. Templates are scored by average texture and minutiae index agreement. Compare shared application-A projections with independent A/B projections across three draws of the IoM keys. Fit separate gallery-search decisions for each draw and condition on the frozen development split, with the original FPIR target. Report development and test rank-1, acceptance, coverage and ties. Schema-8 standalone packages contain only test codes, opaque records and decision/scoring metadata. The [execution record](docs/exec-plans/current/deepprint-iom/execution.md) specifies the comparison and its limits.
