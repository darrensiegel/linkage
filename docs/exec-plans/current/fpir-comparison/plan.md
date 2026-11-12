# FPIR sensitivity comparison

User authorized a comparison at empirical calibration FPIR targets1%,5%,10% for both NBIS and DeepPrint. Apply it to both FVC and NIST, using the retained common-cohort paper rerun.

- Freeze all12 combinations in a timestamped declaration before calculating additional test outcomes. Record prior knowledge: primary test results and NIST DeepPrint alternative calibration counts have already been inspected; this is exploratory, not a new held-out study.
- Bind original run/protocol, calibration inputs, test matrices and truth by SHA-256. Mount them read-only. Preserve original primary outputs.
- Use the existing fitter unchanged; seal every calibration decision before evaluating any test matrix. Keep gallery, captures, recipes, weights and tie rules fixed.
- Apply each frozen decision to the retained test matrix; evaluate privately and report all targets without selecting a winner. No re-extraction or new protection-key trials.
- Verify1% decision/result replay, identical score support and rank-1 across targets, correct denominators, empirical calibration constraint, artifact seals and original hashes. Export aggregate metrics, CSV, report, plot and provenance.

Workspace: `work/fpir-comparison-20261111T182958Z/`. See `declaration.json` there for the exact inputs and prior-knowledge statement.

Completed: all12 fits/evaluations, exact primary replay, independent outcome audit, original-input preservation and aggregate report/CSV/plots/ZIP. See [execution record](execution.md).
