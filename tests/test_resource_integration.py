"""Phase 2 AC-021, AC-022: explicitly opted-in genuine backend verification."""

import os

import pytest

from fplink.config import resolve_config
from fplink.resources import bootstrap, inspect_backends

pytestmark = pytest.mark.integration


@pytest.mark.parametrize("backend", ["nbis", "deepprint"])
def test_real_backend(backend):
    selected = os.environ.get("FPLINK_INTEGRATION_BACKEND", "nbis")
    if selected not in {backend, "all"}:
        pytest.skip("Backend not selected for this integration invocation")
    workspace = os.environ.get("FPLINK_INTEGRATION_WORK_DIR")
    if not workspace:
        pytest.fail("Set FPLINK_INTEGRATION_WORK_DIR to a persistent local workspace")
    config = resolve_config(
        overrides={
            "runtime": {
                "work_dir": workspace,
                "device": "cpu",
                "offline": os.environ.get("FPLINK_INTEGRATION_OFFLINE") == "1",
            },
            "resources": {"verify_sample": True},
            "backends": [backend],
        }
    )
    result = bootstrap(config)
    assert result.successful, result.model_dump_json()
    assert result.outcomes[0].state == "sample_verified"
    diagnosis = inspect_backends(config)
    assert diagnosis.successful
    assert diagnosis.outcomes[0].state == "sample_verified", diagnosis.model_dump_json()
