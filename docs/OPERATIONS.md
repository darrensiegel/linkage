# Operations

## Observability

Local artifacts only: resolved config, resource lock, protocol, failure records, counts, timings, metrics, and report. No hosted telemetry. Exclude secrets, signed URLs, source identities, and image paths from public reports.

## Performance

Record extraction, matching, loading/search, throughput, template size, and hardware separately from downloads/builds. Use bounded-memory exact matching and batch inference; synchronize GPU timings. No latency target is established.

## Rollout

Target Linux x86-64 first. The shell is verified on Linux x86-64 under Docker emulation and Linux ARM64; native macOS is untested. NBIS real samples pass on both Linux architectures; DeepPrint is verified on Linux x86-64 CPU only. Other neural platforms/devices report blocked status. GPU/MPS support is unverified. NBIS must not require a GPU. The README provides a container fallback with read-only data and persistent outputs.

Use project-local `work/` resources, bounded retries, atomic downloads, and validated caches. Offline means no network. Resume only when stage fingerprints agree; preserve completed results. Optional-backend failures produce partial status and nonzero exit unless `--allow-partial` is selected. Feature flags are unnecessary; use explicit config/CLI controls.

NBIS enrollment publishes one attempt per run. Strict resume validates existing results; retry through a new run plus success-only cache. Keep intended coverage on failures. Original enrollment exports remain uncalibrated. Fresh analyses seal calibration, finalize separate schema-2 packages, and retain versioned link/evaluation/report outputs. Full-workflow readback checks bound receipts and compatible tools; no interrupted-stage recovery. Incomplete coverage remains nonzero.

Production DeepPrint uses bounded isolated CPU jobs with configured `inference_batch_size`, `worker_timeout_seconds` and scorer `score_block_size`. `auto` resolves to the verified CPU route; accelerators remain unsupported. Neural templates/caches bind encoder, worker, environment and preprocessing fingerprints. `run --backend all` preserves independent backend evidence but returns nonzero for incomplete requested science. Comparison uses explicit common-successful support with original-cohort coverage alongside fixed-policy paired outcomes. New workflow receipts live under `workflows/ID` without rewriting legacy workflow.json.
