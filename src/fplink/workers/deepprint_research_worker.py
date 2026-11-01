"""Versioned full-upstream preprocessing worker in a separate research environment."""

import hashlib
import importlib
import json
import socket
import sys
import time
from pathlib import Path
from unittest.mock import patch


def main(path):
    job = json.loads(path.read_text())
    root = path.parent.resolve()
    if job["schema_version"] != 2 or Path(job["output_dir"]).resolve() != root:
        raise ValueError("Invalid worker job/output")
    if job["device"] != "cpu" or job["batch_size"] < 1:
        raise ValueError("Only bounded CPU inference is supported")

    def blocked(*args, **kwargs):
        raise RuntimeError("Inference networking is disabled")

    patch.object(socket.socket, "connect", side_effect=blocked).start()
    patch.object(socket, "create_connection", side_effect=blocked).start()
    torch = importlib.import_module("torch")
    np = importlib.import_module("numpy")
    images = importlib.import_module("PIL.Image")
    sys.path.insert(0, job["source_dir"])
    architecture = importlib.import_module("flx.models.deep_print_arch")
    helpers = importlib.import_module("flx.data.image_helpers")
    sys.path.insert(0, str(Path(__file__).parent))
    preprocessing = importlib.import_module("deepprint_preprocessing")
    recipe = job["recipe"]
    binarizer = None
    if recipe["preprocessing"] == "upstream-gabor":
        binarization = importlib.import_module("flx.image_processing.binarization")
        binarizer = binarization.LazilyAllocatedBinarizer(recipe["ridge_width"])
    torch.set_num_threads(job["workers"])
    started = time.monotonic()
    checkpoint = torch.load(job["checkpoint"], map_location="cpu", weights_only=True)
    model = architecture.DeepPrint_TexMinu(8000, 256, 256)
    model.load_state_dict(checkpoint["model_state_dict"], strict=True)
    del checkpoint
    model.eval()
    model_seconds = time.monotonic() - started
    outcomes = []
    inference_seconds = 0.0
    for offset in range(0, len(job["inputs"]), job["batch_size"]):
        batch = job["inputs"][offset : offset + job["batch_size"]]
        tensors, valid = [], []
        for item in batch:
            try:
                content = Path(item["input_path"]).read_bytes()
                if hashlib.sha256(content).hexdigest() != item["source_sha256"]:
                    raise ValueError("Source hash changed")
                with images.open(item["input_path"]) as image:
                    if image.mode != "L":
                        raise ValueError("Expected grayscale capture")
                    tensor, details = preprocessing.preprocess(
                        image, recipe, helpers, binarizer
                    )
                tensors.append(tensor)
                if job.get("previews"):
                    preview = (tensor.squeeze().numpy() * 255).astype(np.uint8)
                    images.fromarray(preview).save(
                        root / (item["slot_id"] + "-processed.png")
                    )
                item["preprocessing_details"] = details
                valid.append(item)
            except (OSError, ValueError, AssertionError):
                outcomes.append(
                    {
                        "slot_id": item["slot_id"],
                        "status": "failed",
                        "error_code": "preprocessing_failed",
                    }
                )
        if not valid:
            continue
        try:
            tick = time.monotonic()
            branches = preprocessing.encode(model, tensors, torch)
            inference_seconds += time.monotonic() - tick
            arrays = [b.detach().cpu().numpy().astype("<f4") for b in branches]
            if any(
                a.shape != (len(valid), 256)
                or not np.isfinite(a).all()
                or not np.allclose(np.linalg.norm(a, axis=1), 1, atol=1e-4, rtol=0)
                for a in arrays
            ):
                raise ValueError("Invalid model vectors")
            vectors = np.concatenate(arrays, axis=1)
            for item, vector in zip(valid, vectors, strict=True):
                target = root / (item["slot_id"] + ".npy")
                np.save(target, vector, allow_pickle=False)
                outcomes.append(
                    {
                        "slot_id": item["slot_id"],
                        "status": "success",
                        "template": target.name,
                        "sha256": hashlib.sha256(target.read_bytes()).hexdigest(),
                        "preprocessing_details": item["preprocessing_details"],
                    }
                )
        except (RuntimeError, ValueError):
            outcomes.extend(
                {
                    "slot_id": i["slot_id"],
                    "status": "failed",
                    "error_code": "batch_inference_failed",
                }
                for i in valid
            )
    by_id = {o["slot_id"]: o for o in outcomes}
    result = {
        "schema_version": 2,
        "outcomes": [by_id[i["slot_id"]] for i in job["inputs"]],
        "timings": {
            "model_load_seconds": model_seconds,
            "inference_seconds": inference_seconds,
        },
        "actual_device": "cpu",
        "torch": torch.__version__,
    }
    (root / "worker-result.json").write_text(json.dumps(result, allow_nan=False))


if __name__ == "__main__":
    main(Path(sys.argv[1]))
