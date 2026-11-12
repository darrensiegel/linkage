# DeepPrint linkage protection — extension 3.9

## Scope and decisions

Add a separate, explicit post-baseline CLI/service. Preserve original NBIS and DeepPrint results. Use independent private orthogonal matrices for texture/minutiae branches in each application. Use existing frozen cohorts, branch weights and calibration policy; never fit on test people. Four linkage conditions: original, shared, application-specific, exposed/recovered. Same-application controls use retained distinct enrollment/probe captures in each application's coordinate system. Reports include pair verification diagnostics, rank-1, acceptance/FPIR, coverage and failures, with explicit scientific limits.

## Ordered implementation

1. Implement QR-generated branch matrices, float64 transforms with validated float32 NPY publication, and inverse recovery.
2. Add versioned protected package schemas and allowlisted standalone loading; preserve historical serialization.
3. Implement immutable experiment orchestration, provenance, private secrets, four linkage conditions, two legitimate controls and aggregate report/readback.
4. Test numeric invariance, weighted/unweighted complete CLI, standalone copied packages, baseline immutability and tamper/duplicate rejection.
5. Run required tooling gates and genuine retained-template FVC/NIST extension experiments. Verify copied installed-wheel linkage without raw/private assets. Record actual observations and limitations.

## Verification and review

Review scientific policy binding, branch independence, privacy boundaries, missing-enrollment accounting, exposed-key inversion and immutable original results. Synthetic numeric fixtures validate contracts only. Genuine experiments reuse retained templates and never reopen the encoder/final-study lifecycle. This is a newly requested exploratory postprocessing analysis of an already observed cohort, not a fresh held-out efficacy test. One key draw per dataset; no key selection.
