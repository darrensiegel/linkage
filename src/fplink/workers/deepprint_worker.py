"""Standalone, isolated inference worker for the inspected upstream release.

Invoked by absolute script path inside the pinned CPU environment; no fplink or
neural dependencies are imported by the orchestration CLI.
"""

from __future__ import annotations

import importlib
import json
import math
import socket
import sys
from pathlib import Path
from typing import Any, Never
from unittest.mock import patch


def main(job_path: Path) -> None:
    job = json.loads(job_path.read_text())
    output = job_path.parent.resolve()
    if Path(job["output_dir"]).resolve() != output:
        raise ValueError("Worker output must be the job directory")

    def no_network(*args: Any, **kwargs: Any) -> Never:
        raise RuntimeError(
            "Worker only supports local checkpoint loading; network is disabled"
        )

    patch.object(socket.socket, "connect", side_effect=no_network).start()
    patch.object(socket, "create_connection", side_effect=no_network).start()
    torch = importlib.import_module("torch")
    np = importlib.import_module("numpy")
    image_module = importlib.import_module("PIL.Image")
    sys.path.insert(0, job["source_dir"])
    architecture = importlib.import_module("flx.models.deep_print_arch")
    helpers = importlib.import_module("flx.data.image_helpers")
    if job["device"] not in {"cpu", "auto"}:
        raise ValueError(
            "This verified worker lock supports CPU only; CUDA/MPS remain unverified"
        )
    torch.set_num_threads(job["workers"])
    checkpoint = torch.load(job["checkpoint"], map_location="cpu", weights_only=True)
    state = checkpoint["model_state_dict"]
    tex_shape = tuple(state["texture_logits.0.weight"].shape)
    minu_shape = tuple(state["minutia_logits.0.weight"].shape)
    if tex_shape != (8000, 256) or minu_shape != (8000, 256):
        raise ValueError(
            "Checkpoint does not match the inspected DeepPrint_TexMinu release"
        )
    model = architecture.DeepPrint_TexMinu(8000, 256, 256)
    model.load_state_dict(state, strict=True)
    del checkpoint, state
    model.eval()
    images = []
    for path in job["inputs"]:
        with image_module.open(path) as image:
            if image.mode != "L":
                raise ValueError("Expected grayscale FVC image")
            array = np.array(image, copy=True)
        # Reuse the upstream FVC TIFF loader's geometry rule without training aug.
        images.append(helpers.pad_and_resize_to_deepprint_input_size(array, fill=1.0))
    with torch.inference_mode():
        result = model(torch.stack(images))
    branches = [result.texture_embeddings, result.minutia_embeddings]
    arrays = []
    for branch in branches:
        array = branch.detach().cpu().numpy().astype(np.float32)
        norms = np.linalg.norm(array, axis=1)
        if (
            array.shape != (2, 256)
            or not np.isfinite(array).all()
            or not np.allclose(norms, 1, atol=1e-4)
        ):
            raise ValueError("Invalid or unnormalized branch embeddings")
        arrays.append(array)
    # Upstream EmbeddingLoader.combine concatenates without another normalization;
    # its CosineSimilarityMatcher.similarity uses a dot product (range -2..2 here).
    vectors = np.concatenate(arrays, axis=1)
    score = float(np.dot(vectors[0], vectors[1]))
    if not math.isfinite(score) or np.any(np.linalg.norm(vectors, axis=1) == 0):
        raise ValueError("Invalid embedding score/norm")
    np.save(output / "embeddings.npy", vectors, allow_pickle=False)
    evidence = {
        "dimension": vectors.shape[1],
        "dtype": str(vectors.dtype),
        "score": score,
        "branch_dimensions": [array.shape[1] for array in arrays],
        "branch_norms": [np.linalg.norm(array, axis=1).tolist() for array in arrays],
        "combined_norms": np.linalg.norm(vectors, axis=1).tolist(),
        "metric": "upstream concatenated texture/minutiae dot product; higher is more similar; no score transformation",
        "normalization": "each branch L2 normalized upstream; concatenation is not renormalized",
        "preprocessing": "upstream pad_and_resize_to_deepprint_input_size(fill=1.0), 299 square; FVC TIFF rule reused for FVC2002; no contrast changes or augmentation",
        "actual_device": "cpu",
        "weights_only": True,
        "torch": torch.__version__,
        "label": "feasibility only; FVC2002 adaptation is not a scientific accuracy claim",
    }
    (output / "worker-result.json").write_text(json.dumps(evidence, indent=2) + "\n")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
