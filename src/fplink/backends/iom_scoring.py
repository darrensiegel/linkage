"""Template-only scoring for fixed-size DeepPrint GRP-IoM codes."""

from pathlib import Path
from typing import Literal

import numpy as np

from fplink.backends.deepprint_scoring import (
    DeepPrintScorer,
    NeuralScoreResult,
    read_numeric_template,
)
from fplink.errors import ResourceError

RECIPE = "deepprint-grp-iom-direct-v1"
METRIC = "DeepPrint GRP-IoM index agreement"
GROUPS = 300
DIRECTIONS = 16


def validate_code(path: Path):
    try:
        code = read_numeric_template(path, "|u1", (2, GROUPS))
        if np.any(code >= DIRECTIONS):
            raise ValueError("Out-of-range IoM index")
        return code
    except (OSError, ValueError, TypeError, SyntaxError, UnicodeError) as exc:
        raise ResourceError("Invalid DeepPrint IoM template") from exc


def index_agreement(a, b, alpha=None):
    # Both branches have the same length, giving their agreements equal weight.
    return float(np.mean(a == b))


class IoMScoreResult(NeuralScoreResult):
    schema_version: Literal[3] = 3  # ty: ignore[invalid-attribute-override]
    metric: Literal["DeepPrint GRP-IoM index agreement"] = METRIC  # ty: ignore[invalid-attribute-override]


class IoMScorer(DeepPrintScorer):
    recipe = RECIPE
    validate = staticmethod(validate_code)
    compare = staticmethod(index_agreement)
    result_model = IoMScoreResult

    @property
    def metric(self):
        return METRIC
