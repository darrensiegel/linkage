# Section 3.9 execution record

Implemented the standalone `protect-deepprint` CLI/service, independent texture/minutiae QR matrices, four linkage conditions, legitimate A/B controls, exposed-key inversion, protected package schemas 5/6, immutable provenance/readback and aggregate JSON/Markdown reporting. Original NBIS/unprotected DeepPrint commands and serialization remain unchanged. Secret matrices stay outside allowlisted attack packages. Tests verify original analysis files remain byte-identical.

## Genuine retained-template evidence

Executed in a network-disabled Linux x86-64 Docker container under macOS ARM64 emulation using the retained `fplink-preprocessing:wheel` environment with current source mounted. No image ingestion, encoder invocation, calibration fitting, new people or lifecycle reopening occurred. This requested extension is exploratory postprocessing of already evaluated populations. One independent random-key trial per dataset was retained, without key selection.

| Dataset / condition | Rank-1 | Correct accepted | Unknown accepted |
|---|---:|---:|---:|
| NIST unprotected | 13/20 | 0/20 | 0/37 |
| NIST shared | 13/20 | 0/20 | 0/37 |
| NIST application-specific | 1/20 | 0/20 | 0/37 |
| NIST exposed/recovered | 13/20 | 0/20 | 0/37 |
| FVC unprotected | 4/4 | 1/4 | 0/1 |
| FVC shared | 4/4 | 1/4 | 0/1 |
| FVC application-specific | 0/4 | 0/4 | 0/1 |
| FVC exposed/recovered | 4/4 | 1/4 | 0/1 |

Both legitimate same-application controls reproduced baseline rank-1 and acceptance counts in each dataset. Across all 1,311 NIST and 25 FVC scores, shared/same-application/recovered scores differed from baseline by at most 1.1920929e-7 and 5.9604645e-8 respectively. No legitimate acceptance decisions changed. FVC pair FMR stayed 0/21 and FNMR 3/4 for the baseline and both legitimate controls. NIST uses the original **reject_all** policy: zero FPIR is mechanical and supplies no useful legitimate acceptance evidence. Independent matrices disrupted direct ranking for these trials; this is no guarantee against adaptive alignment or key compromise. Small, dependent samples and previously observed cohorts preclude population-security claims.

Private outputs: `work/linkage-protection/nist-final/` and `fvc-smoke/`, including reports, aggregate summaries, protected packages, linkage outputs, and private matrices. Numeric receipts: `numerical-verification.json`. Original run/analysis/link inputs are bound by the output manifests; the corresponding prior study receipt is `work/deepprint-study/final-result.json` or `fvc-gabor-smoke.json`. All original source inputs were read only. Historical result files remain intact; synthetic end-to-end tests independently compare the complete original analysis tree before/after.

## Isolation, checks and review

Built the wheel and installed it into a fresh network-disabled Linux container with **only** the wheel, copied application-specific attack packages and output mounted. No repository, raw images, truth, encoder assets or secret matrices were mounted. Both NIST and FVC standalone linkers completed; all score CSVs and prediction CSVs match the originals exactly. Receipts: `work/linkage-protection/isolation-verification.json`. Strict experiment-seal readback passed for both complete result trees.

Required gates passed: `uv sync --locked --group dev`, Ruff check, Ruff format check, `ty check`, `pytest -m 'not integration' -q` (**272 passed, 8 deselected**), and `uv build`. Native macOS Python 3.11.18 ran the offline suite and numeric tests; genuine template postprocessing and isolated linkage used Linux Python 3.11.17. The new numeric/weighted/unweighted CLI tests separately passed 3/3 after the final scientific weight-binding check. No native neural/backend claim is added.

Review covered branch score invariance (including unequal weights), actual inverse recovery rather than substituting original vectors, frozen policy/weight and enrollment bindings, private entropy, template-only exports, full intended-cohort failure accounting, undefined denominators, duplicate/tampered-output rejection and immutable baseline behavior. No unresolved correctness findings. The extension deliberately does not fit attacker alignment or protected-space thresholds, select keys, or provide cryptographic protection guarantees. Colab integration remains roadmap Phase 8.
