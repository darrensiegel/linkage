# Full experiment rerun for paper results

User authorized rerunning the complete experiment and capturing results.

- Run FVC and approved local SD302 through both NBIS and DeepPrint using one shared protocol per dataset and fresh extraction caches.
- Reuse fixed, previously selected recipes: FVC Gabor 1.8/full frame; NIST Gabor 4.0/foreground margin 0.10; equal branch weights. Fit backend-specific rules on calibration only at empirical FPIR target 0.01.
- NIST reuses the declared 120-person population (60 calibration, 60 test) to put both backends on the same cohort. This is a rerun of previously evaluated populations, not a new held-out study. Preserve the historical study and its one-time lifecycle guard.
- Retain one new independent protection-key trial per dataset: shared, application-specific, exposed/recovered, and legitimate same-application controls.
- Mount existing code, resources, prior results and datasets read-only in network-disabled Linux x86-64; write only to a new private workspace. Record exact source/image/environment and resource hashes.
- Verify complete extraction, disjoint splits, stage seals, score preservation and copied-package standalone linkage; capture aggregate counts, rates, timings, plots and provenance for the paper. No threshold or key selection from test results.

Workspace: `work/paper-rerun-20261111T181820Z/`. Execution record will contain final outcomes and checks actually run.

Completed: both datasets/backends, protection, sealed readback, calibration replay, source preservation, six isolated reproductions, and aggregate paper bundle. See [execution record](execution.md).
