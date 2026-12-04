# Fingerprint Template Linkage Experiment

A local Python CLI for developing the experiment in [linkage.md](linkage.md). Final execution and sharing move to Google Colab in [roadmap Phase 8](docs/exec-plans/phases.md).

Phases 1–6 support FVC and approved local NIST SD302 through the same NBIS/DeepPrint workflow: inventory, frozen cohorts, enrollment, calibration, standalone linkage, private evaluation, and aggregate reports. Switch datasets using configuration/arguments only. Both backends run the same frozen protocols with separate calibration and explicit paired comparison. Genuine DeepPrint outcomes were weak; see the Phase 6 execution record. Colab follows in Phase 8.

## Setup and resources

Install [uv](https://docs.astral.sh/uv/getting-started/installation/), then:

```bash
uv python install 3.11
uv sync --locked --group dev
uv run fplink config validate --config configs/fvc-smoke.yaml
uv run fplink workspace init --config configs/fvc-smoke.yaml
uv run fplink datasets fetch --work-dir ./work
uv run fplink bootstrap --backend nbis --work-dir ./work --device cpu --verify-sample
uv run fplink bootstrap --backend deepprint --work-dir ./work --device cpu --verify-sample
uv run fplink doctor --backend all --work-dir ./work --device cpu --verify-sample
```

NBIS needs a compiler and make; bootstrap reports missing prerequisites without installing them. DeepPrint prepares a separate hash-locked CPU environment (Linux x86-64 only), pinned upstream code, and an approximately 835 MiB checkpoint. Its neural dependencies never enter the CLI environment. Default bootstrap checks installation; `--verify-sample` additionally processes two real FVC impressions. Doctor only inspects existing assets/evidence and never installs, downloads, or runs inference.

FVC automatic retrieval uses the publisher's HTTP endpoint because its HTTPS certificate does not match the hostname. Transport hashes record observed provenance, not publisher authentication. If hosting fails, import explicitly:

```bash
uv run fplink datasets fetch --archive /path/DB1_B.zip --offline
uv run fplink datasets fetch --dataset-root /path/DB1_B --offline
uv run fplink bootstrap --backend nbis --nbis-archive /path/nbis_v5_0_0.zip --offline
uv run fplink bootstrap --backend nbis --nbis-bin-dir /path/bin --offline
uv run fplink bootstrap --backend deepprint --source-dir /path/fixed-length-fingerprint-extractors --checkpoint /path/best_model.pyt
uv run fplink bootstrap --backend all --device cpu --verify-sample --offline
```

DeepPrint source/checkpoint imports must match the inspected release in [investigation notes](docs/exec-plans/current/phase2/investigation.md). An offline first installation also needs cached worker wheels and available build prerequisites. Cache reuse validates hashes, current pins, and sample fingerprints. NIST SD302 fetch is deliberately rejected; supply approved extracted local inputs.

## Dataset preparation and NBIS enrollment

```bash
uv run fplink datasets inspect --dataset fvc2002-db1-b --work-dir ./work --offline
uv run fplink prepare --config configs/fvc-smoke.yaml --work-dir ./work --device cpu --offline
# Use the run_dir printed by prepare:
uv run fplink extract --run-dir ./work/runs/RUN
uv run fplink extract --run-dir ./work/runs/RUN --resume --offline
```

Existing roots/archives use the same `--dataset-root` / `--archive` overrides; omit offline to allow missing public resource acquisition. Inspection writes canonical `inventory.csv` and rejection/missing diagnostics under `work/cache/inventory/`; it never enrolls. Incomplete external roots are diagnosable without being registered as valid resources.

FVC smoke preparation freezes 4 calibration fingers (2 overlap/1 A-only/1 B-only) and 6 test fingers (4/1/1), with distinct A/B captures and no repeated source hashes. That means 16 intended enrollment slots: 6 calibration and 10 test. Custom positive smoke counts belong in YAML; insufficient eligible fingers fail explicitly. FVC supports finger-level exploratory claims, with unknown person identity.

Each run preserves config/resource snapshots, inventory, and `protocol.json`; `private/` contains source mapping, immutable intended enrollment/truth, calibration templates, and attempt results/failures/timings. Cohorts/capture choice repeat with the public seed; opaque IDs, fictional names, and record order use separate private randomness. New runs do not expose pairings through the seed.

Extract uses real NBIS and copies successful test records/templates into `attack/nbis/`. Exports contain no source/calibration/truth metadata. These original exports remain **uncalibrated** (`threshold: null`). Calibration publishes a separate schema-2 package. Any failed slot remains in the original cohort and exits 1, including with `allow_partial`. Partial successful subsets never become a complete cohort.

Enrollment is published once per run. `--resume` validates existing files, source/tool identity, and returns the recorded complete/incomplete result without retrying failures. For new work or an interrupted/stale run, prepare a new run; validated successes are reused from `work/cache/enrollment/nbis/`. Outputs are never silently replaced.

Template-only scoring is a Python service, independent of source data/private truth:

```python
from pathlib import Path
from fplink.backends.nbis import NbisBackend
from fplink.protocol.export import load_export

config, records = load_export(Path("./work/runs/RUN/attack/nbis"))
backend = NbisBackend(Path("/path/to/nbis/bin"))
backend.score_matrix(records["b"], records["a"], Path("./scores.csv"), workers=2)
```

Use the matching NBIS build recorded in private enrollment metadata. Scores are genuine higher-is-more-similar BOZORTH3 values. CSV/result metadata preserve ordered IDs and explicit failed/empty states; they contain no accepted-link decisions. Score outputs must be fresh paths. Templates remain biometric artifacts.

## Complete experiment and separate stages

```bash
uv run fplink run --config configs/fvc-smoke.yaml --work-dir ./work --device cpu --offline
# Or use the run from prepare/extract:
uv run fplink calibrate --run-dir ./work/runs/RUN --offline
uv run fplink link --attack-dir ANALYSIS/attack/nbis --output ./links/RESULT --nbis-bin-dir /path/bin --offline
uv run fplink evaluate --run-dir ./work/runs/RUN --analysis-dir ANALYSIS --predictions ./links/RESULT
uv run fplink report --run-dir ./work/runs/RUN --analysis-dir ANALYSIS --evaluation-dir EVALUATION
uv run fplink run --run-dir ./work/runs/RUN --resume --offline
```

Use the exact paths printed by each command. Analyses live under `RUN/experiments/nbis/ID/`; predictions, evaluations and reports are versioned and sealed. Standalone link needs only the finalized package and the matching NBIS tools, supplied explicitly or together on PATH. Post-enrollment stages require no raw images. Readback validates identities and settings; it never retries interrupted stages or chooses the latest result.

Default calibration selects a gallery-maximum threshold using calibration probes only. Tagged reject-all is a valid conservative policy; missing support blocks fitting. Explicit `calibrate --method fixed --fixed-threshold VALUE` is sensitivity analysis. In default FVC smoke mode, one calibration unknown gives 100-percentage-point empirical FPIR resolution; zero observed errors cannot establish 1% population performance. Reports show counts, conditional and original-cohort denominators, unavailable outcomes, separate pairwise rates, descriptive test sweeps and timings. Any incomplete scientific coverage exits 1, even with `allow_partial`.

## Switching datasets and approved SD302 inputs

The same commands and processing services support both datasets. Create complete local copies of `configs/fvc-smoke.yaml` and `configs/nist-main.yaml`, supplying your input/tool/workspace paths. Then only the configuration argument changes:

```bash
uv run fplink run --backend nbis --config "$FVC_CONFIG"
uv run fplink run --backend nbis --config "$NIST_CONFIG"
```

FVC uses finger-level smoke partitions; NIST uses person-disjoint main partitions, one right-index finger per person by default, 30/70 calibration/test and 60/20/20 union overlap/A-only/B-only. Deterministic rounding and realized counts are saved; insufficient nonempty cohorts fail explicitly. Actual A/B device selection is recorded, and differing devices do not establish separate sessions. Use YAML `dataset.finger_position`, `capture_types`, `a_device`, `b_device` or CLI `--a-device`/`--b-device` to select explicitly.

SD302 must be obtained with approval separately. No restricted fetch or automatic unpack happens during inspection/run. Use caller-supplied directories for archives and a separate extracted destination; the b archive exceeds the generic 4 GiB expansion budget:

```bash
uv run fplink datasets unpack-local --archive "$SD302_ARCHIVES/sd302b.zip" \
  --output "$SD302_EXTRACTED/b" --max-expanded-bytes 8589934592
uv run fplink datasets unpack-local --archive "$SD302_ARCHIVES/sd302d.zip" \
  --output "$SD302_EXTRACTED/d" --max-expanded-bytes 1073741824
uv run fplink datasets inspect --dataset nist-sd302 --nist-root "$SD302_EXTRACTED" \
  --errata "$SD302_ARCHIVES/ERRATA_SD302.txt" --offline
uv run fplink run --config "$NIST_CONFIG" --nist-root "$SD302_EXTRACTED" \
  --a-device U --b-device V --nbis-bin-dir "$NBIS_BIN" \
  --errata "$SD302_ARCHIVES/ERRATA_SD302.txt" --offline
```

`unpack-local` writes a fresh `content/` tree and local receipt. Original archives stay unchanged; an optional `--expected-sha256` verifies the approved publisher hash. Only b/d are needed initially. The adapter accepts wrapped trees recursively, validates publisher checksum CSVs, and uses existing 500 DPI grayscale rolled/plain/supplied single-finger segments. It excludes palms, latent imagery, slap composites, photographs, challenger imagery and EBTS; it never crops slaps or resamples 1000 DPI variants into independent captures. Known ambiguous R segmented thumbs require documented corrections; they are excluded automatically. Missing errata/checksum evidence is explicitly noted.

For custom metadata/pairs, `--manifest selection.csv` accepts the canonical `inventory.csv` columns plus optional `pair_id,side` (`side=a|b`). `metadata_provenance` is a JSON object of strings. All Capture columns must be present; nullable fields may be blank. Give two rows per explicit pair sharing a pair ID and the same physical finger, with distinct acquisitions/hashes. Omit both pair columns/values for automatic pairing. Duplicate, conflicting, unsafe, stale, or unsupported assertions fail with row diagnostics; membership/splits are allocated by the protocol, not the CSV. Renamed paths need documented source/acquisition/identity/DPI evidence; overrides cannot bypass supported-category restrictions. Errata corrections need the errata hash, original position, and correction reason. See [the exact manifest contract](docs/exec-plans/current/phase5/fdd.md#6-data-model--storage).

With an explicit root, the manifest is a capture allowlist while inventory retains root-wide diagnostics. Without a root, image references are relative to the manifest parent and only referenced imagery is inventoried; resolved `dataset.inventory_scope` records this choice. Image references cannot escape that base. Do not place run outputs in an input directory. Source-dependent readback verifies snapshots; post-enrollment linkage/evaluation need only their respective artifacts.

Keep all data, real inventories/manifests, participant metadata, templates and runs local and out of git. Honor NIST's accepted research/nonredistribution/de-identification/deletion terms and acknowledge the Nail to Nail Fingerprint Capture Challenge in publications. Opaque templates are still biometric artifacts.

## Configuration and artifacts

Precedence: defaults → YAML → explicitly supplied CLI values; `--no-offline` overrides YAML `offline: true`. Relative paths resolve from the invocation directory; `~` expands, environment variables do not. Use `fplink <command> --help` for options.

`workspace init` saves immutable `work/config.resolved.yaml`; repeating identical setup preserves it. Resource operations save separate effective settings, requests, logs, and outcomes under `work/downloads/operations/`. The atomic `work/resources.lock.json` catalogs hashes, provenance, environments, builds, and sample evidence. Templates/evidence live under `work/cache/feasibility/`. External inputs remain read-only. Do not nest a workspace inside source inputs.

Readiness distinguishes `missing`, `invalid`, `blocked`, `installed`, and `sample_verified`. All-backend bootstrap attempts each independently. Any requested failure exits 1 unless `--allow-partial` is explicit and at least one succeeds at the requested depth. Invalid arguments/configuration exit 2. Configuration validation and doctor are read-only.

Keep datasets, models, templates, environments, and runs out of version control. `work/` is ignored; add custom workspaces to local ignores. Templates remain biometric artifacts.

## Verification

```bash
uv run ruff check .
uv run ruff format --check .
uv run ty check
uv run pytest -m "not integration"
uv build
```

Python 3.11.17/uv 0.13.1 checks run on Linux x86-64 under Docker emulation. Offline tests block networking and use synthetic inputs. Genuine integration covers both backend feasibility checks, enrollment/scoring, and the complete NBIS workflow. Copied-package linkage also runs from an installed wheel in a separate network-disabled container with no repository/raw/private mount. See [Phase 4 evidence](docs/exec-plans/current/phase4/execution.md) and [Phase 5 dual-dataset evidence](docs/exec-plans/current/phase5/execution.md) for counts and limitations. Native macOS, GPU/MPS, and Colab remain unverified.

Run integration only against prepared local assets:

```bash
FPLINK_RUN_INTEGRATION=1 FPLINK_INTEGRATION_BACKEND=all \
FPLINK_INTEGRATION_OFFLINE=1 FPLINK_INTEGRATION_WORK_DIR="$PWD/work" \
uv run pytest -m integration
```

For the approved NIST integration test, supply local inputs explicitly (ordinary tests never need them):

```bash
FPLINK_RUN_INTEGRATION=1 FPLINK_NIST_ROOT="$SD302_EXTRACTED" \
FPLINK_NIST_ERRATA="$SD302_ARCHIVES/ERRATA_SD302.txt" \
FPLINK_NBIS_BIN_DIR="$NBIS_BIN" FPLINK_NIST_WORK_DIR="$NIST_WORK" \
uv run pytest -q -s tests/test_phase5_integration.py
```

## Linux container fallback

This provides compiler/make and keeps outputs under persistent `work/`. Optional external datasets are mounted read-only; replace the example path. Catalogs/environments contain absolute paths, so reuse the same mount locations. Bootstrap itself does not install system packages.

```bash
docker run --rm --platform linux/amd64 -v "$PWD:/workspace" \
  -v /path/DB1_B:/data:ro -w /workspace \
  -e UV_PROJECT_ENVIRONMENT=/tmp/fplink-env python:3.11-bookworm sh -c \
  'python -m venv /tmp/uv && /tmp/uv/bin/pip install uv==0.13.1 &&
   /tmp/uv/bin/uv sync --locked --group dev &&
   /tmp/uv/bin/uv run fplink bootstrap --backend nbis --verify-sample --dataset-root /data'
```

### DeepPrint and backend comparison (Phase 6)

Use the same dataset configurations and workflow for either backend:

```bash
fplink run --config "$FVC_CONFIG" --backend all --device cpu --inference-batch-size 8
fplink run --config "$NIST_CONFIG" --backend all --device cpu --inference-batch-size 8
```

Inputs and workspaces are caller supplied; approved NIST roots contain extracted supported captures. The same command changes only its configuration argument. Both backends use one frozen protocol and identity assignment, then calibrate independently. `run --backend deepprint` selects only neural enrollment/linkage. The pinned inference environment initially supports Linux x86-64 CPU; no accelerator/native macOS support is claimed. Prepare verified assets with `bootstrap`, then use `--offline` for execution without network access.

To add another backend to an existing prepared run, use `extract --run-dir "$RUN" --backend deepprint`, then `calibrate --run-dir "$RUN" --backend deepprint`. Use its returned finalized attack path with `link --attack-dir "$ATTACK" --output "$OUTPUT"`, then the existing evaluate/report commands and returned analysis paths. DeepPrint standalone linkage needs numeric templates and the installed CLI, without torch, images, truth or encoder assets. Individual stage commands select one backend; `all` belongs to workflow/resource orchestration.

`compare --run-dir "$RUN" --nbis-analysis-dir "$NBIS_ANALYSIS" --deepprint-analysis-dir "$DEEPPRINT_ANALYSIS" --output "$COMPARISON"` compares sealed analyses on their original cohorts and explicitly identified common-successful support. It requires one bound evaluation per selected analysis. The paired view restricts the gallery and keeps the existing calibration policies, so it is descriptive and is not newly calibrated matched-FPIR evidence. Missing mates remain enrollment failures; exclusions and denominators stay visible. `run --backend all` calls this same comparison service.

Tune `runtime.inference_batch_size`, `runtime.score_block_size` and `runtime.worker_timeout_seconds` in YAML or their CLI equivalents. For fixed-policy two-backend experiments, supply `calibration.backend_fixed_thresholds` with separate `nbis` and `deepprint` values. Incomplete requested coverage/backends remain nonzero even with partial resource setup enabled. Templates and private outcomes remain restricted local biometric artifacts.

### Corrected DeepPrint preprocessing investigation

The Phase 6 baseline used grayscale padding/resizing and omitted upstream's dataset-level Gabor binarization. Its results remain the historical baseline; equality with earlier feasibility vectors did not establish complete upstream preprocessing parity. The separate [investigation](docs/exec-plans/current/deepprint-preprocessing/execution.md) corrects and measures that omission.

Use [NIST Gabor config](configs/deepprint-nist-gabor.yaml) or [FVC Gabor config](configs/deepprint-fvc-gabor.yaml) with caller-supplied roots. These use the same commands/services; ridge width and geometry are explicit configuration, never inferred by downstream dataset branches. The absent `deepprint` section deliberately preserves historical grayscale behavior for compatible readback. Do not interpret the example configuration alone as a fresh held-out study: reserve unused people and a declared protocol first.

The new optional `deepprint` section controls `preprocessing: upstream-gabor|grayscale`, positive `ridge_width`, optional `foreground_margin`, and optional `texture_weight` in [0,1]. Gabor runs **after** crop, white padding and 299-square resize. Foreground cropping is an image-only Gaussian-smoothed intensity rule with a fixed margin; it uses no mate or identity information. A separate locked CPU environment adds headless OpenCV while preserving the historical neural environment. Recipe/helper/worker/environment changes invalidate extraction caches; score-only weights reuse embeddings but bind new decisions and schema-4 packages. Equal alpha0.5 is half the historical sum, so thresholds use a different numeric scale.

`diagnose-branches --run-dir "$RUN" --analysis-dir "$ANALYSIS" --output "$PRIVATE_DIAGNOSTICS"` reports texture/minutiae/combined ranking, genuine/impostor distributions, mate margins and gallery hub counts. Per-record outcomes remain private.

For an explicitly declared held-out study, prepare the frozen selected configuration, then use `study-calibrate --run-dir "$RUN" --declaration "$DECLARATION" --selection "$SELECTION" --output "$PRELIMINARY"`. Only calibration slots are encoded. `study-final --run-dir "$RUN" --preliminary "$PRELIMINARY" --output "$FINAL"` opens final extraction only after the selected recipe and calibration decision are sealed, requires exact calibration replay, and prevents reopening the same declaration. These Python services reuse canonical enrollment/cache, fitting, linkage, evaluation and reporting. Declaration/selection artifacts are private caller-owned JSON, not redistributable biometric fixtures.

## DeepPrint linkage protection (section 3.9)

After an ordinary DeepPrint experiment finishes, run the separate extension:

```bash
uv run fplink protect-deepprint \
  --run-dir /absolute/run \
  --analysis-dir /absolute/run/experiments/deepprint/ANALYSIS \
  --baseline-link /absolute/run/experiments/deepprint/ANALYSIS/links/LINK \
  --output /absolute/private-work/protection
```

The existing NBIS minutiae and unprotected DeepPrint analyses stay intact. This third result set contains `report.md`, aggregate `summary.json`, and distinct `shared`, `application_specific`, and `exposed` attack/link directories. `legitimate_a` and `legitimate_b` score the same retained enrollment/probe captures with the same application key on both sides, reporting genuine/impostor pair diagnostics as well as search metrics. Each key has independent 256×256 orthogonal matrices for the texture and minutiae branches. No encoder, training, new source captures or test-set calibration is involved.

The four linkage conditions are original vectors (the supplied baseline), a shared transform, independent A/B transforms, and recovery after both matrices are exposed. The exposed condition actually inverts the transformed vectors using the compromised matrices. Every condition retains the original calibrated threshold/reject-all policy and branch weight; rank-1 remains useful when the policy rejects all. A reject-all policy supplies no nontrivial legitimate acceptance evidence. Float32 rounding may affect exact ties or threshold boundaries.

The parent output is **private**: it contains biometric templates, scores and `private/*_key.npy`. Never distribute that directory. Only an individual `*/attack` directory is an allowlisted standalone package; it can be passed to `fplink link` without keys, source images, truth, torch or OpenCV. `exposed/attacker_keys` explicitly models compromise. Secrets use independent private entropy and restrictive directory/file permissions. Retain the sealed output to reproduce the particular random-key trial; do not select keys based on test outcomes. `--resume` verifies that retained experiment instead of generating new keys. A fresh execution requires a new output directory.

This demonstrates reduced **direct** linkage for one key draw, not cryptographic security: rotations preserve geometry, permit alignment attacks and are invertible with exposed keys. Genuine retained-embedding evidence and checks are in the [extension execution record](docs/exec-plans/current/linkage-protection/execution.md).

## GRP-IoM on original DeepPrint embeddings

Pass the prepared run and its finalized DeepPrint analysis.

```bash
uv run fplink iom-deepprint \
  --run-dir /absolute/run \
  --analysis-dir /absolute/run/experiments/deepprint/ANALYSIS \
  --output /absolute/private-work/iom
```

The experiment hashes the original DeepPrint texture and minutiae vectors directly with Gaussian random projection Index-of-Max (GRP-IoM). It uses 300 groups of 16 directions per branch and averages the fraction of matching indices for the two branches. Three projection-key draws each compare an application-A same-key control with separate A/B keys. Each draw and condition fits its own gallery-search rule on the frozen development split at the original FPIR target. Rank-1 and acceptance are reported separately.

The sealed output contains `report.md`, aggregate `summary.json`, private keys and development artifacts, and test attack/link directories under each draw. Pass an individual test attack directory to `fplink link` for key-free standalone scoring. `--resume` verifies the existing output. Keep the experiment and individual biometric packages private. See the [methods and retained results](docs/exec-plans/current/deepprint-iom/execution.md).
