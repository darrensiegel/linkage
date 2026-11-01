"""Production worker orchestration and success-only neural template cache."""

import shutil
import time
from pathlib import Path
from uuid import uuid4

from fplink.artifacts import checked_path, read_json
from fplink.backends.base import NeuralExtractionResult as ExtractionResult
from fplink.backends.deepprint import check
from fplink.backends.deepprint_scoring import (
    METRIC,
    RECIPE,
    DeepPrintScorer,
    validate_vector,
)
from fplink.errors import ResourceError
from fplink.resource_io import atomic_json, digest, fingerprint, run_checked

WORKER = Path(__file__).resolve().parents[1] / "workers/deepprint_enroll_worker.py"


class DeepPrintBackend:
    def __init__(self, record, runtime):
        self.record = record
        self.runtime = runtime
        self.recipe = record.get("enrollment_recipe")

    def fingerprint(self):
        check(self.record)
        from fplink.backends.deepprint import validate_checkpoint

        validate_checkpoint(Path(self.record["paths"]["checkpoint"]))
        content = {
            "backend": "deepprint",
            "recipe": RECIPE,
            "metric": METRIC,
            "source_revision": self.record["revision"],
            "checkpoint": self.record["checkpoint_sha256"],
            "worker": digest(WORKER),
            "lock": self.record["worker_lock_sha256"],
            "environment": self.record["environment_inventory"],
            "preprocessing": "upstream pad_and_resize_to_deepprint_input_size(fill=1.0);299;grayscale;no augmentation",
        }
        if self.recipe is not None:
            from fplink.backends.deepprint_research import (
                HELPER,
                LOCK,
                check_environment,
            )
            from fplink.backends.deepprint_research import (
                WORKER as research_worker,
            )

            check_environment(self.record["research_environment"])
            content.update(
                worker=digest(research_worker),
                helper=digest(HELPER),
                lock=digest(LOCK),
                environment=self.record["research_environment"][
                    "environment_inventory"
                ],
                preprocessing={
                    k: v for k, v in self.recipe.items() if k != "texture_weight"
                },
            )
        return {**content, "identity": fingerprint(content)}

    def extract_slots(self, slots, source, private, cache, identity):
        results = {}
        pending = []
        from fplink.resource_io import safe_path

        safe_path(Path(cache.absolute().anchor), cache.absolute())
        cache.mkdir(parents=True, exist_ok=True)
        started = time.monotonic()

        def failure(slot, code):
            return ExtractionResult(
                status="failed",
                source_sha256=slot.capture.source_sha256,
                backend_fingerprint=identity,
                error_code=code,
            ), None

        def cache_path(slot):
            return checked_path(
                cache,
                fingerprint(
                    {
                        "source": slot.capture.source_sha256,
                        "backend": identity,
                        "geometry": [
                            slot.capture.width,
                            slot.capture.height,
                            slot.capture.dpi,
                        ],
                    }
                ),
            )

        for slot in slots:
            try:
                path = checked_path(source, slot.capture.relative_path)
                if digest(path) != slot.capture.source_sha256:
                    raise ResourceError("Source hash changed")
                directory = cache_path(slot)
                candidates = sorted(directory.glob("*.npy"))
                found = None
                for template in candidates:
                    try:
                        evidence = read_json(template.with_suffix(".json"))
                        if evidence != {
                            "sha256": digest(template),
                            "backend": identity,
                            "source": slot.capture.source_sha256,
                        }:
                            continue
                        validate_vector(template)
                        found = template
                        break
                    except (OSError, ValueError, ResourceError):
                        continue
                if found is not None:
                    results[slot.record_id] = (
                        ExtractionResult(
                            status="success",
                            source_sha256=slot.capture.source_sha256,
                            backend_fingerprint=identity,
                            template_sha256=digest(found),
                            template_bytes=found.stat().st_size,
                            cached=True,
                        ),
                        found,
                    )
                else:
                    pending.append(
                        {
                            "slot_id": slot.record_id,
                            "input_path": str(path),
                            "source_sha256": slot.capture.source_sha256,
                        }
                    )
            except (OSError, ValueError, ResourceError):
                results[slot.record_id] = failure(slot, "source_validation_failed")
        job_dir = private / "worker"
        job_dir.mkdir()
        worker_timings = {}
        if pending:
            job = {
                "schema_version": 2,
                "operation": "enroll",
                "inputs": pending,
                "output_dir": str(job_dir),
                "source_dir": self.record["paths"]["source"],
                "checkpoint": self.record["paths"]["checkpoint"],
                "device": "cpu",
                "workers": self.runtime.workers,
                "batch_size": self.runtime.inference_batch_size,
            }
            worker = WORKER
            python = self.record["worker_python"]
            if self.recipe is not None:
                from fplink.backends.deepprint_research import WORKER as research_worker

                worker = research_worker
                python = self.record["research_environment"]["worker_python"]
                job["recipe"] = self.recipe
            atomic_json(job_dir / "job.json", job)
            try:
                run_checked(
                    [
                        python,
                        "-I",
                        "-B",
                        str(worker),
                        str(job_dir / "job.json"),
                    ],
                    cwd=job_dir,
                    timeout=self.runtime.worker_timeout_seconds,
                    log=private / "worker.log",
                )
                output = read_json(job_dir / "worker-result.json")
                outcomes = output["outcomes"]
                if output["schema_version"] != 2 or [
                    o["slot_id"] for o in outcomes
                ] != [i["slot_id"] for i in pending]:
                    raise ResourceError("Invalid worker result mapping")
                worker_timings = output["timings"]
                by_id = {s.record_id: s for s in slots}
                for outcome in outcomes:
                    slot = by_id[outcome["slot_id"]]
                    if outcome["status"] != "success":
                        results[slot.record_id] = failure(
                            slot, outcome.get("error_code", "worker_failed")
                        )
                        continue
                    template = checked_path(job_dir, outcome["template"])
                    validate_vector(template)
                    if (
                        template.stat().st_nlink != 1
                        or digest(template) != outcome["sha256"]
                        or digest(checked_path(source, slot.capture.relative_path))
                        != slot.capture.source_sha256
                    ):
                        raise ResourceError("Worker template/source changed")
                    directory = cache_path(slot)
                    directory.mkdir(parents=True, exist_ok=True)
                    target = directory / (uuid4().hex + ".npy")
                    shutil.copyfile(template, target)
                    atomic_json(
                        target.with_suffix(".json"),
                        {
                            "sha256": digest(target),
                            "backend": identity,
                            "source": slot.capture.source_sha256,
                        },
                    )
                    results[slot.record_id] = (
                        ExtractionResult(
                            status="success",
                            source_sha256=slot.capture.source_sha256,
                            backend_fingerprint=identity,
                            template_sha256=digest(target),
                            template_bytes=target.stat().st_size,
                        ),
                        target,
                    )
            except (OSError, ValueError, KeyError, TypeError, ResourceError):
                for slot in slots:
                    if slot.record_id not in results:
                        results[slot.record_id] = failure(
                            slot, "worker_failed_or_invalid_output"
                        )
        atomic_json(
            private / "worker-timings.json",
            {
                **worker_timings,
                "total_seconds": time.monotonic() - started,
                "batch_size": self.runtime.inference_batch_size,
                "device": "cpu",
            },
        )
        return [results[s.record_id] for s in slots]

    def score_matrix(self, probes, gallery, output_path, *, workers=1):
        return DeepPrintScorer(
            self.fingerprint()["identity"],
            self.runtime.score_block_size,
            self.recipe.get("texture_weight") if self.recipe is not None else None,
        ).score_matrix(probes, gallery, output_path, workers=workers)
