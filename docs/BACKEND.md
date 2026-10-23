# Backend

## Service Architecture

A local staged pipeline, with no server. Services resolve configuration, initialize workspaces, acquire/import resources, and prepare/check NBIS and isolated DeepPrint. FVC and approved local SD302 adapters feed canonical groups/pairs into the same frozen-protocol and backend-selected enrollment/scoring services. Calibration, package-only linkage, private evaluation, aggregate reporting, and full NBIS/FVC orchestration are implemented. Dataset-specific input, validation, pairing and descriptions stay in adapters; downstream stages use capabilities, canonical data and frozen context. Follow [linkage.md](../linkage.md).

## Backend Boundaries

NBIS exposes `NbisBackend.fingerprint`, `extract`, and `score_matrix` with typed capture/template references. DeepPrint production enrollment uses the isolated batch worker; its template-only NumPy scorer needs no neural runtime. Registry-owned dispatch, versioned manifests and separate backend analyses preserve one frozen cohort. Scoring accepts template references only. Cache by source hash plus preprocessing and code/weights fingerprints. Never convert failed extraction into a valid zero template.

NBIS uses checked, timed subprocess argument arrays and verified coordinate/image conventions. DeepPrint uses verified pretrained assets, inference mode, upstream preprocessing, and finite nonzero vectors. Isolate failures and worker dependencies; never substitute random embeddings.
