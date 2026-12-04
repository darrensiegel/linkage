# Security

## Requirements

Keep images, templates, weights, source metadata, and runs out of git. Preserve dataset terms; SD302 requires user-supplied approved data. Do not automate restricted access or accept gated terms.

Reject archive traversal/unsafe links and HTML masquerading as assets. Record hashes and provenance; a locally computed hash does not prove authenticity. Load only trusted selected checkpoints with restricted loading where compatible; never dataset-provided pickles.

Attack packages contain allowlisted opaque records/templates and scoring compatibility config only; private truth/raw paths and calibration populations stay outside. Phase 3 enrollment exports are explicitly uncalibrated and have no usable threshold. Private ID/name/order randomness must be independent of public protocol seeds; audit hidden entries too. Templates remain biometric artifacts, not automatically safe publication material. No secrets or signed access URLs in logs/reports.

DeepPrint protection outputs contain private orthogonal matrices in addition to biometric templates; the whole extension directory is private (0700, secret files 0600). Copy only individual allowlisted `*/attack` packages for standalone linkage. `exposed/attacker_keys` deliberately models compromise. Orthogonal transformations preserve geometry and are invertible; they are a research demonstration, not an irreversibility or cryptographic-security guarantee.

The IoM extension keeps Gaussian projection keys in private files (0600) under a private experiment directory (0700). Individual schema-8 attack directories omit keys, original embeddings, development data and truth. Treat IoM codes as biometric assets. Use each attack directory in isolation because opaque record IDs are shared across conditions for paired evaluation.
