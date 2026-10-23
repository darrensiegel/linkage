"""Phase 5 AC-016, AC-028..031: canonical preparation boundary."""

from fplink.datasets.adapters import adapter
from fplink.datasets.preparation import resolve_inventory
from fplink.protocol.enrollment import load_run, prepare_run


def test_existing_adapter_and_readback(phase3_config):
    from pathlib import Path

    root, data, _ = resolve_inventory(phase3_config)
    assert root == phase3_config.dataset.root
    assert len(data.records) == 80
    context = adapter(phase3_config.dataset.name).context(data)
    assert context["split_unit"] == "finger"
    run = Path(prepare_run(phase3_config)["run_dir"])
    protocol = load_run(run)[1]
    assert protocol.schema_version == 1
    assert protocol.counts["test"]["union"] == 6
