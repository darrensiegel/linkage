# Tooling

## Commands

The shell uses `src/fplink`, the `fplink` console entry point, `uv_build`, and a development dependency group in `pyproject.toml`. Resolved dependencies are retained in `uv.lock`; use locked setup below. Linux x86-64 (emulated) and ARM64 checks pass with Python 3.11.17/uv 0.13.1; native macOS is untested. Neural packages live only in the isolated worker environment. Ruff excludes resource/build trees; ty explicitly checks src/tests.

Required commands:

```bash
uv sync --locked --group dev
uv run ruff check .
uv run ruff format --check .
uv run ty check
uv run pytest -m "not integration"
uv build
```

Use `uv add` / `uv add --group dev` to resolve dependencies and generate the lock. Avoid global pip installs. These commands are implementation completion gates; see the Phase 4 execution record for the verified results.

Tool references: [uv](https://docs.astral.sh/uv/), [uv_build](https://docs.astral.sh/uv/configuration/build-backend/), [Ruff](https://docs.astral.sh/ruff/), [ty](https://docs.astral.sh/ty/), [pytest](https://docs.pytest.org/en/stable/).

## Required Gates

Lint, format, type checking, offline unit tests, and package build must pass for implementation changes. External integration runs require explicit opt-in and recorded resource/platform versions.
