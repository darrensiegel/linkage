"""AC-002, AC-003, AC-015: metadata and read-only shell entry points."""

from importlib.metadata import requires, version

from typer.testing import CliRunner

from fplink.cli import app


def test_version_and_help(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    runner = CliRunner()
    for args in ([], ["--help"], ["--version"]):
        result = runner.invoke(app, args)
        assert result.exit_code == 0, result.output
    assert runner.invoke(app, ["--version"]).stdout.strip() == version("fplink")
    assert list(tmp_path.iterdir()) == []


def test_base_dependencies_are_lightweight():
    dependencies = requires("fplink") or []
    assert not any(
        "torch" in dep.lower() or "nbis" in dep.lower() for dep in dependencies
    )
