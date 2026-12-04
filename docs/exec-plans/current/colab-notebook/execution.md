# Standalone FVC notebook execution

Initial delivery, now at [colab.ipynb](../../../../notebooks/colab.ipynb): one standalone notebook with 13 executable cells, 11 explanatory Markdown cells, genuine aggregate table outputs and a comparison plot. Upload it into Colab and Run all. It contains the simplified experiment code directly; it neither imports nor installs `fplink`. Only pinned public FVC/NBIS/DeepPrint resources are acquired. No restricted dataset, restricted-data adapter, local identity mapping, biometric template, secret matrix or source image is included in the notebook.

## Scope and preservation

Embedded FVC-only inventory and smoke partitioning, NBIS build/extraction/BOZORTH3, isolated frozen DeepPrint Gabor worker, gallery-max calibration, allowlisted template-only packages/search, private evaluation, four protection conditions and legitimate A/B matching controls. Dataset dispatch, NIST support, general CLI/config machinery, multi-run recovery and production artifact schemas are omitted. Notebook packages have a deliberately simpler self-contained format; they are consumed by the embedded linker, not the project's CLI. Failures stop extraction explicitly; scoring failures remain unscorable in metrics. The aggregate export contains no raw/private artifacts.

Before work, snapshotted 105 existing source/config/test/build-input files, including the then-uncommitted protection extension. After completion, **all 105 hashes are identical**. No existing implementation, test, configuration, pyproject or lock file was changed. Only the new notebook and this new work-item directory were added for this request. Original datasets, model weights, tools and experiment results were mounted read-only during notebook validation.

## Genuine execution and outputs

Executed every code cell in a Linux x86-64 CPU container under macOS ARM64 Docker emulation, Python 3.11.17. Validation mounted the notebook, its validation/output directory, pinned public archives/checkpoint and tools/environments; **no project source or private historical experiment directories were available to the executing notebook**. Networking was disabled during full scientific execution. Local-file options supplied the same public assets whose hashes are embedded in the notebook. A separate fresh NBIS build and separate fresh hash-locked neural installation exercised the setup code, and the final full run used those freshly built dependencies.

Final private trial: `work/notebook-build/runtime/run-e8223ec16e658014/`. All 16 selected captures produced genuine NBIS and DeepPrint templates (6 calibration, 10 test), with zero extraction or comparison failures. The notebook retains only aggregate outputs and plots from this run.

| Condition | Rank-1 | Correct accepted | Unknown FPIR |
|---|---:|---:|---:|
| NBIS minutiae | 4/4 | 4/4 | 0/1 |
| DeepPrint unprotected | 4/4 | 1/4 | 0/1 |
| Shared matrices | 4/4 | 1/4 | 0/1 |
| Application-specific matrices | 0/4 | 0/4 | 0/1 |
| Exposed/recovered matrices | 4/4 | 1/4 | 0/1 |
| Legitimate application A | 4/4 | 1/4 | 0/1 |
| Legitimate application B | 4/4 | 1/4 | 0/1 |

Frozen NBIS threshold: 39. Frozen weighted DeepPrint threshold: 0.9570196866989136. Both were fitted on calibration captures only. Shared/legitimate scores differed from baseline by at most 5.9604645e-8; recovered scores by at most 2.9802322e-8. No legitimate acceptance decisions changed. Secrets are retained privately, outside the template-only packages. Earlier development executions validated notebook mechanics; no recipe, threshold or matrix was selected based on test linkage. The displayed final trial is the final build-validation run, not the best of a key search.

## Verification

- Notebook schema validated using `nbformat`; all 13 code cells compile and have successful execution outputs. Normal formatting/import cleanup preserved those genuine outputs.
- Exact calibration-policy parity with the existing project on both fresh score matrices; evaluation parity for all seven rows, including rank-1, correct acceptance, FPIR and pair FMR/FNMR.
- All 16 fresh neural vectors compared against the retained original FVC preprocessing recipe by source hash: maximum component difference 6.7055225e-8 (tolerance 1e-6). No historical experiment was rewritten or refitted.
- Ten hand-matrix reference checks covered ties, negative neural scores, failed rows, reject-all and threshold selection. Notebook scoring functions use only package inputs and compatible tools.
- Complete FVC inventory/source preservation, original baseline preservation, frozen-policy checks, orthogonality checks and legitimate/recovered score tolerance passed inside the notebook.
- Public asset endpoints returned ZIP/checkpoint responses during live header/prefix checks. Full retained assets were hash-verified before use. Publisher availability is not guaranteed; exact local-file fallbacks are documented in the notebook.
- Fresh NBIS build passed. Fresh neural installation passed with embedded hashes and both CPU/PyPI indexes. Setup validation caught and fixed virtual-environment symlink resolution, normalized dependency names, and the need for the PyPI OpenCV index. Source extraction now excludes upstream example datasets/notebooks; only code/notices are extracted.
- Restricted-data/path/import audit passed; no project imports, SD302 identifiers or private historical paths appear in the delivered notebook. The sole embedded PNG output is an aggregate chart. Aggregate ZIP allowlist passed: metrics JSON, Markdown report, comparison PNG and public provenance JSON only.
- Repository checks passed: Ruff check and format check (including notebook), `ty check`, `pytest -m 'not integration' -q` (**272 passed, 8 deselected**), and `uv build`. No dependencies were added to the project.

Private verification receipts: `work/notebook-build/reference-verification.json`, `final-verification.json`, `implementation-before.json`, and the final trial's aggregate/private receipts. Validation scaffolding stays in ignored `work/`; the distributable artifact is the single notebook.

## Limits

Hosted Google Colab was not accessed or executed; this is a Colab-targeted notebook validated in Linux, with that distinction stated in its introduction. Fresh setup was validated separately from the network-disabled full scientific run; kernel display libraries were supplied by the validation environment rather than reinstalled in that run. The small, previously observed FVC development sample has ten fingers of unknown person grouping and one unknown probe per split. It cannot substantiate population FPIR, person-level performance or cryptographic-security claims. The notebook reports one retained private-key trial; different keys may yield different direct-linkage rankings. Adaptive alignment/known-pair attacks remain outside scope.

## Follow-up: fully online, no local-input paths

The current notebook supersedes the original optional local/offline setup described above. Removed all local archive/checkpoint inputs, prebuilt NBIS/neural overrides, environment-variable configuration, kernel-install skipping and artifact-cache reuse. Each Run all creates a fresh unique `/content/fvc-linkage-*` directory, downloads all four public assets, compiles NBIS and installs the isolated locked neural environment. The only runtime files consumed are standard platform dependencies and files downloaded/created by that run. No repository or previous experiment state is required.

Verified the **entire revised notebook** from a fresh Linux x86-64 container using system Python, with networking enabled and only the notebook plus an empty validation/output directory mounted. No assets, tools, neural environments, project source, datasets or previous experiment state were mounted. Actual HTTP downloads of FVC, official NBIS source, pinned DeepPrint source and pretrained weights all passed SHA-256 checks. Kernel dependencies were installed; NBIS compiled from downloaded source; the neural environment installed from public package indexes and passed pin verification. All 13 code cells then completed, with 16/16 genuine extractions per backend and all baseline/protection/control evaluations complete. These online-run outputs replace the previous validation outputs in the delivered notebook.

Online trial: `run-b9bdc7834bc838fa`. NBIS and unprotected/shared/exposed/legitimate DeepPrint rank-1 remained 4/4; application-specific direct linkage was 0/4. NBIS correct acceptance was 4/4; original/shared/exposed/legitimate DeepPrint correct acceptance was 1/4, application-specific 0/4; all unknown FPIRs were 0/1. Shared/legitimate score changes were at most 5.9604645e-8, exposed recovery at most 2.9802322e-8, with zero legitimate acceptance changes. No recipe, policy or key was selected based on this repeat used to validate mandatory online setup.

Ruff lint/format, notebook schema/compile/success-output checks, ten hand-matrix parity checks and scans rejecting local-input/environment override references passed. All 105 existing implementation/config/test files remain byte-identical. Private receipts: `work/notebook-online/mounts.json` and `verification.json`. Hosted Colab remains untested; the online Linux clean-run test removes the earlier retained-local-asset limitation. The original experiment implementation remains untouched.

## Follow-up — direct GRP-IoM

The current `colab.ipynb` applies GRP-IoM to the original DeepPrint vectors. Each of three draws compares the same application key on both sides with separate A and B keys. Each comparison fits its own rule on the frozen calibration fingers. The notebook shows FVC only, with one point per draw in the rank-1 and correct-acceptance charts. The embedded outputs are the aggregate table and chart from the run below.

Executed every nonempty code cell in a fresh Linux x86-64 CPU container under macOS ARM64 emulation with Python 3.11.17. The notebook downloaded and verified the four public assets, built NBIS, installed the pinned neural environment and extracted 16/16 genuine templates per backend. All 96 IoM codes matched independent recomputation from the original vectors. The six copied test packages reproduced scores and predictions, baseline hashes stayed fixed within the run, and the exported ZIP passed its four-file allowlist.

| FVC test condition | Rank-1 | Correct accepted |
|---|---:|---:|
| NBIS | 4/4 | 4/4 |
| DeepPrint unprotected | 4/4 | 1/4 |
| IoM, same key | 4/4 in all draws | 1/4 in all draws |
| IoM, separate keys | 0/4, 2/4, 0/4 | 0/4 in all draws |

The first separate-key draw accepted four wrong links for probes with a mate and one for the sole unknown probe. The other two separate-key draws selected reject-all. This clean run used fresh keys and the small FVC cohort. Its counts describe the saved run, separate from the paper's trials. Aggregate ZIP and verification receipt are under ignored `work/notebook-iom/`. Hosted Colab remains untested. Notebook schema and code compilation, Ruff, ty, wheel build and all 277 offline tests passed.
