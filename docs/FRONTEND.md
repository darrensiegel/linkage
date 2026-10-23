# Frontend

## UI Rules

The initial interface is the local `fplink` CLI; Phase 8 converts the experiment to Google Colab for execution and result sharing. Follow command names in [linkage.md](../linkage.md). CLI overrides YAML; save resolved config before execution.

The shell adds `config validate` (read-only) and `workspace init` (safe snapshot persistence); resource fetch/bootstrap/doctor are operational; FVC/NIST inspect/prepare and NBIS extract are operational; run/calibrate/link/evaluate/report are operational for NBIS and DeepPrint on FVC smoke and local SD302 main protocols. `run --backend all` prepares once; staged commands select one backend. `compare` binds two analyses on explicit common-successful support. Switch using only CLI/configuration arguments; no alternate pipeline or code edits. NIST roots/manifest/errata remain caller supplied; unpack-local is explicit. Enrollment failures exit nonzero and preserve intended cohorts; original enrollment exports remain uncalibrated; analyses publish separate finalized packages. Show actionable errors, stage progress, artifact locations, and partial-run status. Reports use Matplotlib plots and concise Markdown with aggregate counts, denominators, exclusions, and limitations.
