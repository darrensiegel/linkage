# DeepPrint Preprocessing Investigation - Execution Record

## Scope from plan.md

Execute all six phases sequentially under user authorization.

## Implementation Blocks

All six phases completed sequentially. Final scientific results and closure gates are recorded below.

## Test Blocks

Harness preflight and phase checks recorded below.

## Work-Item Sync

Keep intake/design/plan and canonical proofs aligned with actual behavior.

## Review Loop

Review follows passing tests.

## Done Definition

All phase gates, tests, review and genuine evidence must pass.

## Phases 1–2: Baseline, Population Freeze and Diagnostics

Before new matching, snapshotted both Phase6 result trees and the original feasibility/production workers and lock. Kept original environments and resource catalogs unchanged. A metadata-only declaration reserves120 previously unused NIST people,60 calibration and60 final, disjoint from the historical40 development people. Both new populations have20 overlap,3 A-only,37 B-only (gallery23, probes57). Another40 available people remain unused. Private declaration/manifests live under ignored work/deepprint-study.

Added private template-only diagnostics with red-to-green synthetic rank/margin/hub and uncertainty tests. Baseline NIST rank1: texture3/17, minutiae4/17, equal3/17; mean normalized mate-minus-best-impostor margins are negative in all three. Baseline FVC: texture2/4, minutiae2/4, equal3/4. These are exploratory old-population diagnostics, not new final results.

Strict real checkpoint loading confirmed all573 BatchNorm buffers exactly equal checkpoint values. Reversing the two genuine reference inputs changed vectors by0.0. Found an upstream singleton-batch squeeze bug (IndexError); the separate research worker duplicates a singleton during evaluation and discards its duplicate. It does not modify upstream source/weights or the historical worker.

## Phase 3: Upstream Preprocessing and Separate Environment

Pinned upstream source already hashes all consulted files, including Gabor binarization and dataset transforms. New explicit optional recipe selects grayscale/upstream-gabor, ridge width, image-only foreground margin and score-only branch weight. A separate hash-locked environment adds headless OpenCV5.0.0.93; original neural pins/environment are unchanged. Setup used public package indexes; scientific execution uses network-disabled containers.

Full-frame wrapper tensors equal direct pinned dataset-loader geometry plus actual LazilyAllocatedBinarizer output exactly for two development NIST PNGs (SD4-derived4.0) and the two genuine FVC reference images (FVC2004-derived1.8). Private previews have visible binary ridge structure and foreground fractions about0.167–0.199. Real batch-order difference0.0, singleton workaround maximum component difference5.96e-8 (tolerance1e-6). Exact worker-versus-upstream vector parity follows below.

Historical Phase 3 checkpoint: six focused offline tests initially passed (diagnostics, foreground rule, uncertainty, recipe/cache identities and weighted template-only package flow); full regression and genuine development/final checks remain pending. No final-population embedding or score has yet been produced.

## Development Retry and Review Findings

The first Gabor/fullframe development run reached10/17 rank1 versus baseline3/17. The next crop exposed a pinned-helper assertion on odd dimension differences; it failed all slots visibly without publishing a successful result. Retained the failed run. The research helper now adds at most one white pixel to the shorter dimension before invoking upstream padding; unchanged full-frame even-sized inputs retain exact parity. Input assertion errors become per-input failures. Repeated the identical predeclared candidates under a new attempt directory after the geometry-only bug fix; no candidate set or final people changed.

Upstream complete-path check after that fix: processed tensors remain exactly equal; research-worker vectors differ from direct pinned loader/binarizer/model by at most5.96e-8 on both two-input NIST and FVC cases (tolerance1e-6). Inspected a private binary preview: visible ridge structure with black background, without publishing biometric previews.

Harness-review found two scoring bindings to correct before final calibration: finalization could accept a threshold fitted at another alpha because extraction identity intentionally excludes weight, and provider.score_matrix omitted its configured alpha. Added versioned weighted calibration input/decision schema2, explicit alpha checks at finalization, and provider dispatch. Historical decisions remain schema1 with unchanged serialization. Synthetic cross-weight rejection and end-to-end weighted template-only tests cover these fixes.

## Phase 4: Controlled Development and Selection

After the parity-padding bug fix, repeated the same predeclared geometry set sequentially on the historical40 development people; no fresh final person was encoded or scored. Combined-branch rank1 on17 known development probes: fullframe10/17; foreground margin0.10 gives14/17; margin0.25 gives12/17. Historical grayscale baseline is3/17 on that same scientific development cohort. Geometry selection used rank1 count, then normalized mate margin and declared candidate order. The selected crop then underwent the predeclared five-alpha grid, which selected alpha0.5 (equal branch weights). Selection was sealed before new calibration under work/deepprint-study/selection.json.

Selected new recipe: actual upstream Gabor ridge width4.0 after deterministic image-only foreground crop with10% margin, white square/parity padding and299-square resize; equal branch weights. The weighted mean convention is half the historical sum, so its numeric thresholds are on a different scale even with equal branch weights. No learned model weights, test-derived alignment, runner-up margins or rotated multitemplate rule were introduced.

## Review and Lifecycle Gates Before Final Evaluation

Follow-up review confirmed weighted schema2 decisions bind alpha, finalizer rejects mismatched-alpha exports and provider scoring routes the configured weight. Research services enroll calibration slots first, seal the preliminary decision, then permit final extraction; normal calibration must reproduce that exact decision identity before any test linkage. Synthetic lifecycle testing verifies only calibration inputs before sealing, then only uncached test inputs, exact replay and duplicate-final rejection.

Added declaration-bound exclusive final marker in addition to per-run marker, preventing a second prepared run from reopening the same study declaration. Review confirmed this guard, with no remaining blockers. Historical pre-final checkpoint: full offline suite266 passed (seven integration cases deselected), ty/lint pass; final consolidated gates follow genuine evaluation. Beginning calibration on the60 newly reserved calibration people only, while all60 final people remain unencoded.


## Phase 5: Fresh Calibration and One Final Evaluation

The selected Gabor4 / foreground margin0.10 / alpha0.5 recipe first encoded only80 calibration slots. Both fresh splits contain60 people,20 known probes,37 unknown probes and gallery23. Calibration at empirical FPIR target0.01 selected **reject_all**: no eligible threshold supported any correct accepted calibration identification. The sealed decision was replayed exactly (identity `61ca0dc0f53cfebacc24d48ae9a356274674432a544e958efe2c41f64e1cb860`) before final linkage. Only after sealing were80 final slots encoded; all160 slots succeeded. Declaration-level and per-run exclusive guards prevent reopening this final study.

Final rank1 was13/20 (65%). Correct accepted0/20, wrong known accepted0, known rejected20; unknown accepted0/37, rejected37. This is not a useful nontrivial operating point. Zero observed false identifications follows mechanically from reject-all. Reported Wilson95 interval is[0,0.09406]; the zero-count one-sided exact95 upper bound is0.07777 under independent-person assumptions. The sample cannot support a1% population-FPIR claim. Final13/20 is a separate population from development14/17; only development3/17 versus14/17 is a paired baseline comparison.

A separate exploratory FVC smoke used the same services with Gabor1.8/fullframe/alpha0.5: all16 slots succeeded, rank1 was4/4, correct accepted1/4 at threshold0.9570197463035583, wrong known accepted0, unknown accepted0/1. These previously seen finger-level data provide integration evidence, not held-out performance evidence.

## Phase 6: Verification and Review Closure

A network-disabled installed-wheel container received only the template package and a writable linkage-output directory: no source checkout, raw images, private truth, torch or cv2. Its1,311 scores and57 predictions exactly reproduced the production linkage. Private evaluation/report readback then passed in a separate analysis copy. Read-only checks confirmed all240 reserved source captures, both historical result trees, historical workers/lock and original environment unchanged. Both legacy FVC/NIST workflow readbacks passed.

The delegated review found and verified fixes for weighted-policy binding and declaration-wide final reuse. Final review found no remaining blockers. Added membership-count and reserved-manifest checks strengthen declaration binding; regression tests cover altered counts. No final condition was rerun or tuned after its one evaluation.

Private receipts are retained under ignored `work/deepprint-study`: `baseline-snapshot.json`, `declaration.json`, `invariance.json`, `upstream-parity/parity.json`, `development-attempt2/`, `selection.json`, `preliminary-calibration/`, `final-result.json`, `fvc-gabor-smoke.json` and `verification.json`. Biometric previews, per-record outcomes, manifests and identity mappings remain private. Commands and caller-supplied configuration examples are in README.md; no dataset location is compiled into the implementation.

Final commands passed in Linux x86-64: `uv sync --locked --group dev --offline`, Ruff lint and format check, `ty check`, `pytest -m "not integration" -q` (**269 passed,8 deselected**), and `uv build --offline` (wheel/sdist). The opt-in retained-study integration test separately passed1/1 without reopening or rescoring final people. The final installed wheel also reopened the completed isolated linkage successfully via strict `--resume`.

Work-item validation and requirements structure checks pass. Independent nested auditing verifies all5 FR and10 AC statuses, actual proof paths and FDD/plan/source references. The installed requirements tool reads only top-level criteria and assumes a Git root. To avoid its filesystem-root scan in this workspace without .git, its implementation-complete check ran against a bounded temporary source/test/work-item mirror with a root marker and an equivalent flattened criterion list. This is validation scaffolding, not Git history or commit provenance. Review and experiment receipts remain local; native macOS/accelerator execution and population performance remain unverified.
