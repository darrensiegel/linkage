"""Worker-only image rules; actual Gabor transform is imported from pinned upstream."""

import math


def foreground_box(image, margin):
    from PIL import ImageFilter

    if margin is None:
        return (0, 0, *image.size)
    if not math.isfinite(margin) or not 0 <= margin <= 1:
        raise ValueError("Foreground margin must be between zero and one")
    mask = image.filter(ImageFilter.GaussianBlur(radius=8)).point(
        lambda value: 255 if value < 220 else 0
    )
    box = mask.getbbox()
    if box is None:
        raise ValueError("No image foreground")
    left, top, right, bottom = box
    dx = math.ceil((right - left) * margin)
    dy = math.ceil((bottom - top) * margin)
    return (
        max(0, left - dx),
        max(0, top - dy),
        min(image.width, right + dx),
        min(image.height, bottom + dy),
    )


def preprocess(image, recipe, helpers, binarizer=None):
    import numpy as np

    box = foreground_box(image, recipe.get("foreground_margin"))
    crop = image.crop(box)
    parity_padding = [0, 0]
    if (crop.width - crop.height) % 2:
        from PIL import ImageOps

        parity_padding = [1, 0] if crop.width < crop.height else [0, 1]
        crop = ImageOps.expand(crop, border=(0, 0, *parity_padding), fill=255)
    tensor = helpers.pad_and_resize_to_deepprint_input_size(
        np.array(crop, copy=True), fill=1.0
    )
    if recipe["preprocessing"] == "upstream-gabor":
        if binarizer is None:
            raise ValueError("Missing upstream binarizer")
        tensor = binarizer(tensor)
    return tensor, {
        "crop_box": list(box),
        "input_size": list(image.size),
        "parity_padding_right_bottom": parity_padding,
        "foreground_fraction": float((tensor > 0).float().mean())
        if binarizer is not None
        else None,
    }


def encode(model, tensors, torch):
    # Pinned upstream squeezes batch dimension for a singleton. Evaluation-mode
    # duplication preserves the image and avoids altering upstream source/weights.
    batch = tensors if len(tensors) > 1 else tensors * 2
    with torch.inference_mode():
        result = model(torch.stack(batch))
    return [
        result.texture_embeddings[: len(tensors)],
        result.minutia_embeddings[: len(tensors)],
    ]
