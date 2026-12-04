# Standalone FVC Colab notebook

Create one self-contained `.ipynb` with simplified embedded FVC-only experiment code and brief Markdown between major steps. Include pinned resource setup, NBIS minutiae, frozen DeepPrint Gabor extraction, disjoint-finger calibration/test, template-only linkage, private evaluation, orthogonal protection and aggregate comparison. No NIST data, source paths, templates or results; no imports/install of this project. Preserve every existing implementation/config/test file byte for byte, including the uncommitted protection extension.

Validate notebook schema and executable cells; run actual FVC extraction and all conditions in Linux with retained verified public assets. Exercise downloader/build setup independently where practical, compare scientific invariants and reference services without editing them, and record platform, outputs and actual limits. Deliver a clean notebook with no biometric/key output, retaining genuine aggregate results only. Hosted Colab execution cannot be claimed without testing there.

## Follow-up: mandatory online setup

Remove every optional uploaded/local asset, prebuilt backend, neural-environment and work-directory override. Eliminate artifact cache reuse. Every Run all creates a fresh runtime directory, downloads FVC/NBIS/DeepPrint source/checkpoint with SHA-256 verification, builds NBIS and installs the embedded locked neural environment. Only files generated/downloaded during that run are consumed. Verify the complete workflow with no input assets/tools/environments mounted; retain original implementation hashes.

## Follow-up: direct GRP-IoM

Update `notebooks/colab.ipynb` to apply GRP-IoM to the original DeepPrint vectors. Keep the FVC selection, NBIS and unprotected DeepPrint baselines, and online setup. Fit separate development rules for three same-key and separate-key comparisons. Replace the protection table and chart with per-draw results. Run the notebook and verify the original-vector encoding, standalone scoring, and aggregate ZIP.
