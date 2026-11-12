# FPIR sensitivity comparison — 2026-11-11

Completed all12 declared combinations: FVC/NIST × NBIS/DeepPrint × empirical calibration FPIR targets1%,5%,10%. Private outputs are in ignored `work/fpir-comparison-20261111T182958Z/`; aggregate paper outputs and ZIP are under that directory.

## Declaration and scope

`declaration.json` (SHA-256 `0221d49279196324af6f37d3f3541a9c8c1fcae3bebe7c457898f3a9270f0eb3`) fixes all targets, both methods/datasets, existing recipes/weights/cohorts, the unchanged gallery-max fitter and reporting of every target. It explicitly records that original test outcomes and NIST DeepPrint alternative calibration counts were already known. Thus this is a declared exploratory sensitivity analysis, not a new held-out study or independent preregistration.

All12 calibration rules were fitted from the retained calibration-only inputs and sealed in `all-calibration-frozen.json` before calculating additional test outcomes. Each rule was applied to the identical original test matrix. No inference, extraction, rescoring, new keys, margin rule, or selection of a target from test results occurred. Original primary results remain intact.

## NIST test results

| Calibration FPIR target | NBIS correct accepted | NBIS unknown accepted | DeepPrint correct accepted | DeepPrint wrong known accepted | DeepPrint unknown accepted |
|---|---:|---:|---:|---:|---:|
| 1% | 19/20 | 0/37 | 0/20 | 0 | 0/37 |
| 5% | 20/20 | 1/37 | 1/20 | 0 | 0/37 |
| 10% | 20/20 | 1/37 | 8/20 | 1 | 4/37 |

NIST rank-1 stays20/20 for NBIS and13/20 for DeepPrint. NBIS thresholds are30,25,25. DeepPrint rules are reject-all, threshold0.9542958736419678, threshold0.900281548500061. DeepPrint calibration correct/unknown acceptance counts are0/20 and0/37;2/20 and1/37;8/20 and3/37. NBIS calibration counts are15/20 and0/37;17/20 and1/37 for both higher targets.

At the10% calibration target, DeepPrint test unknown FPIR is4/37 (10.8%); test error is not constrained to equal the calibration target. Including its one wrong known acceptance gives accepted-link precision8/13 (61.5%). NBIS accepted-link precision is19/19 at1% and20/21 at both higher targets.

FVC thresholds and predictions are identical at all three targets: NBIS39 gives4/4 correct accepted; DeepPrint0.9570197463035583 gives1/4. Both have0/1 unknown acceptance and4/4 rank-1. One unknown calibration probe forces zero unknown accepts at all three targets, so the grid cannot change this rule.

## Verification and captured artifacts

- Original1% decisions, predictions and evaluation counts replay exactly for all four dataset/backend combinations.
- Rank-1, gallery/probe support and coverage remain unchanged across targets; no failed comparisons or unscorable probes.
- Verified calibration constraints, all calibration/evaluation/aggregate seals, source/runner hashes, frozen-decision marker, and direct threshold application to every probe maximum.
- Independently recounted all12 sets of saved private outcomes and matched the aggregate outcome counts, known denominators and rank-1 totals.
- Existing repository and original artifacts were mounted read-only in a network-disabled Linux x86-64 container; only the new workspace was writable. All declared original hashes remain unchanged. No implementation changed, so no repository-wide implementation gates were rerun.
- Exported `paper-results/comparison.md`, `comparison.csv`, `metrics.json`, `comparison.png`, `comparison.pdf`, `provenance.json`, and sealed `manifest.json`; verified the seven-file aggregate ZIP allowlist and CRC. No raw images, templates, truth, private outcomes or per-record scores are in the export.

`paper-results.zip` is the complete aggregate bundle. The private parent retains the declaration, hashes, calibration decisions, frozen marker, per-target predictions/outcomes, stage seals, execution log, renderer, container provenance and independent verification receipt. Population error guarantees remain unsupported by these small, previously evaluated cohorts. FVC person identity is unavailable. These results supplement the primary1% experiment; no target was promoted to primary based on test performance.
