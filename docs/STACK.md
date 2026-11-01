# Stack

## Languages

Python 3.11 is the explicit orchestration baseline in [linkage.md](../linkage.md). A newer interpreter requires verified dependency/backend compatibility; neural workers may use a separate version.

## Frameworks

Base dependencies: Typer, Pydantic, PyYAML, and Pillow. NBIS 5.0.0 is native C. DeepPrint uses pinned upstream source/checkpoint and a separate hash-locked CPU environment (torch/torchvision/NumPy/Pillow); see its worker lock. Matplotlib provides headless aggregate plots; its NumPy dependency stays in the base environment. pandas and scikit-learn are unnecessary for current metrics.

Use uv for environments and locking, `uv_build` for packaging, Ruff for lint/format, ty for type checking, and pytest with pytest-cov and Hypothesis for verification. Dependency constraints are in `pyproject.toml`; exact runtime/dev versions are pinned in `uv.lock`. Linux container installation/builds were verified with Python 3.11.17 and uv 0.13.1.

## Storage

Local JSON/JSONL, YAML, CSV, non-pickle NumPy templates, and plots. No database service. Source data and biometric artifacts stay under the local workspace or user-supplied read-only roots.

Explicit DeepPrint Gabor recipes use a separate research lock/environment adding headless OpenCV5.0.0.93. Neural/CV dependencies remain outside the base CLI and legacy neural environment.
