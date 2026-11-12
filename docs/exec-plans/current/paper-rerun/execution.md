# Full experiment rerun — 2026-11-11

Completed fresh FVC2002 DB1_B and approved local SD302 experiments with both NBIS and DeepPrint, paired comparisons and the DeepPrint protection extension. All outputs are persisted in ignored private `work/paper-rerun-20261111T181820Z/`. Existing implementation, datasets, tools, model environments and previous result trees were mounted read-only. No notebook or implementation source changed.

## Frozen scope

Both backends used the same selected captures and membership within each dataset. FVC: four calibration fingers (2 overlap, 1 A-only, 1 B-only) and six test fingers (4 overlap, 1 A-only, 1 B-only). NIST: 60 calibration people and 60 test people, each split comprising 20 overlap, 3 A-only, 37 B-only; gallery 23 and probes 57. Selection exactly reproduces the latest declared populations and captures. These are previously evaluated cohorts, not a new held-out study; historical one-time study artifacts/guards were preserved.

DeepPrint recipes were fixed before execution: FVC full-frame Gabor1.8; NIST Gabor4.0 with foreground margin0.10; equal texture/minutiae weights. Each backend independently fitted its rule on calibration only at empirical unknown-probe FPIR target0.01. Test outcomes did not change settings. One new independent protection-key trial was retained per dataset without selection.

## Results

| Condition | FVC rank-1 | FVC correct accepted | NIST rank-1 | NIST correct accepted |
|---|---:|---:|---:|---:|
| NBIS | 4/4 | 4/4 | 20/20 | 19/20 |
| DeepPrint unprotected | 4/4 | 1/4 | 13/20 | 0/20 |
| Shared keys | 4/4 | 1/4 | 13/20 | 0/20 |
| Application-specific keys | 2/4 | 0/4 | 0/20 | 0/20 |
| Exposed/recovered keys | 4/4 | 1/4 | 13/20 | 0/20 |
| Legitimate application A | 4/4 | 1/4 | 13/20 | 0/20 |
| Legitimate application B | 4/4 | 1/4 | 13/20 | 0/20 |

No wrong known links were accepted. Unknown accepted counts were0/1 for FVC and0/37 for NIST in every condition. FVC thresholds: NBIS39, DeepPrint0.9570197463035583. NIST: NBIS30, DeepPrint **reject_all**. NIST DeepPrint zero acceptance/FPIR is mechanical under that rule, not evidence of a useful accepted-match operating point. The new FVC application-specific rank-1 differs from the prior key trial, illustrating key-draw variability; no trial was discarded or selected.

## Verification

- 16 FVC and160 NIST templates freshly extracted per backend: **352 successful extractions**, zero cache hits, zero extraction failures. Test matrices have25 FVC and1311 NIST comparisons per condition, with no failed comparisons.
- Verified calibration/test group separation, NIST person separation, distinct selected source hashes, exact historical scientific selection, source preservation, complete enrollment support and original/conditional rank-1 agreement.
- Recomputed every calibration decision from its retained calibration-only input, obtaining exactly the sealed decision identity. All completed workflows and protection-stage seals passed readback.
- Shared/legitimate/recovered scores differed by at most1.1920928955078125e-7 from original DeepPrint, with zero changed acceptance decisions. Verified branch orthogonality, actual exposed-key copies and inverse recovery (maximum template component difference7.450580596923828e-9).
- Built the current source wheel offline. A separate network-disabled container installed it and linked six copied packages: NBIS, original DeepPrint and application-specific DeepPrint for each dataset. Only packages, NBIS tools, wheel, runner and output were mounted; no repository, raw images, truth, encoder assets or keys. All six score/prediction CSV pairs are byte-identical to the originals.
- Hashed all 61 implementation/configuration/build-input files before and after; all unchanged. Aggregate export excludes per-record scores, source images, templates, truth and keys. Explicit nine-file ZIP allowlist, CRC and SHA-256 checks passed. No implementation changed, so repository-wide implementation gates were not rerun; this execution instead exercised the genuine pipeline and artifact/isolated-link checks above.

## Captured artifacts

- `paper-results/results.md`: experimental results, counts, rules, methods context and limits.
- `paper-results/results.csv` and `metrics.json`: counts/rates, coverage, uncertainty, calibration candidates/support and timings.
- `paper-results/comparison.png` and `comparison.pdf`: paper-exportable comparison charts.
- `paper-results/provenance.json`, `verification.json`, `isolation-verification.json`, `SHA256SUMS.json`: provenance/integrity evidence.
- `paper-results.zip`: aggregate-only bundle of those nine files.
- Private parent workspace: resolved configurations, scientific preflight, workflow/protection receipts, full new runs/templates, logs, source snapshot, build wheel and isolation evidence. Keep it private.

Linux x86-64 CPU execution used Python3.11.17 under Docker emulation on macOS ARM64, with a4-CPU container limit and networking disabled. The original checkpoint, pinned source and hash-locked environments were reverified and reused; extraction caches were fresh. Scientific execution ran18:19:14–18:22:01UTC; verification/export followed. Timings are environment-specific, not native-hardware benchmarks. NIST data acknowledge the Nail to Nail Fingerprint Capture Challenge. Small unknown counts, FVC unknown person grouping, previously evaluated populations and one-key trials limit interpretation; no population FPIR or adaptive-attack resistance claim is added.
