# GRP-IoM on original DeepPrint embeddings

`iom-deepprint` reads the original DeepPrint embeddings from finalized test packages and their bound development enrollment. It applies 300 groups of 16 independent standard-Gaussian directions to each 256-dimensional texture and minutiae branch, stores the zero-based argmax indices, and scores the equally weighted mean of branch index agreement. The transform follows [Jin et al.](https://doi.org/10.1109/TIFS.2017.2753172).

Three fresh projection-key pairs per dataset were retained in execution order. The same-key control uses the A projections for both databases. The independent-key condition uses each database's own projections. Each draw and condition fits a gallery-search rule on the frozen development split at the original 1% empirical FPIR target. Development/test separation is person-level for SD302 and finger-level for FVC. All rules are written before creating test IoM codes. Both datasets used original embeddings from the [paper rerun](../paper-rerun/execution.md).

## Retained test results

| Dataset | Original DeepPrint rank-1 | IoM same-key rank-1 | IoM independent-key rank-1 | Same-key correct accepted | Independent-key correct accepted |
|---|---:|---:|---:|---:|---:|
| SD302 | 13/20 | 12/20, 14/20, 12/20 | 0/20, 2/20, 2/20 | 0/20 in all draws | 0/20 in all draws |
| FVC2002 DB1_B | 4/4 | 4/4 in all draws | 2/4, 0/4, 0/4 | 1/4 in all draws | 0/4 in all draws |

SD302 same-key development rank-1 was 15/20, 16/20 and 15/20, with 0/20, 0/20 and 1/20 correct acceptance. FVC same-key development rank-1 was 2/2 and correct acceptance was 1/2 in all draws. No unknown test probe was accepted in either condition. All independent-key SD302 rules and two independent-key FVC rules selected reject-all. The other independent-key FVC rule accepted one wrong known link on test.

The three draws reuse the same captures. FVC has one development unknown, so its empirical FPIR changes in 100-percentage-point increments. The results measure direct index agreement with private keys and establish neither population unlinkability nor resistance to other linkage methods. Same-key SD302 ranking remains useful for comparison, but none of the rules accepted a correct same-key test link there.

## Artifacts and verification

Both sealed runs and their reports are in the private `work/iom-direct/{nist,fvc}/` directories. They were produced on macOS ARM64 with Python 3.11.18 and NumPy 2.4.6. The original enrollment and finalized analyses were read only. The finalized input records and templates must match the sealed original enrollment export. Schema-8 attack packages bind that source package identity. Earlier exploratory output directories remain preserved separately.

The offline contracts check both splits against directly recomputed codes and run the CLI from base DeepPrint artifacts alone. Standalone linkage uses only an individual schema-8 package and requires no projection keys or source embeddings.

All 1,056 development and test codes matched direct recomputation with the saved keys. Both output seals passed readback. One copied attack package per dataset reproduced scores and predictions byte for byte using the built wheel in a network-disabled Linux x86-64 container. Receipts are under `work/iom-direct/`. Locked sync, Ruff, ty, package build and offline pytest passed with 277 tests and 8 integration tests deselected.
