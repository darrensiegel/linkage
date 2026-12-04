"""Typer presentation adapters; services remain directly callable from Python."""

from __future__ import annotations

import json
from importlib.metadata import version
from pathlib import Path
from typing import Annotated, Literal

import typer

from fplink.config import DatasetName, Device, resolve_config, serialize_config
from fplink.errors import ConfigError, ResourceError, WorkspaceError
from fplink.workspace import initialize_workspace

BackendSelection = Literal["nbis", "deepprint", "all"]
app = typer.Typer(
    help="Fingerprint template linkage research CLI.", pretty_exceptions_enable=False
)
config_app = typer.Typer(
    help="Validate effective configuration without running experiments."
)
workspace_app = typer.Typer(help="Initialize a local development workspace.")
datasets_app = typer.Typer(help="Dataset acquisition and inspection commands.")
app.add_typer(config_app, name="config")
app.add_typer(workspace_app, name="workspace")
app.add_typer(datasets_app, name="datasets")


def show_version(value: bool) -> None:
    if value:
        typer.echo(version("fplink"))
        raise typer.Exit()


@app.callback(invoke_without_command=True)
def main(
    ctx: typer.Context,
    version_flag: Annotated[
        bool, typer.Option("--version", callback=show_version, is_eager=True)
    ] = False,
) -> None:
    if ctx.invoked_subcommand is None:
        typer.echo(ctx.get_help())


def not_implemented(stage: str) -> None:
    typer.echo(f"{stage}: not implemented in this application shell.", err=True)
    raise typer.Exit(3)


def configuration_command(action: str):
    """Share an explicit option signature across configuration-driven commands."""

    def command(
        config: Annotated[
            Path | None, typer.Option("--config", help="YAML configuration file.")
        ] = None,
        dataset: Annotated[DatasetName | None, typer.Option("--dataset")] = None,
        backend: Annotated[BackendSelection | None, typer.Option("--backend")] = None,
        work_dir: Annotated[Path | None, typer.Option("--work-dir")] = None,
        run_dir: Annotated[Path | None, typer.Option("--run-dir")] = None,
        analysis_dir: Annotated[Path | None, typer.Option("--analysis-dir")] = None,
        seed: Annotated[int | None, typer.Option("--seed")] = None,
        workers: Annotated[int | None, typer.Option("--workers", min=1)] = None,
        inference_batch_size: Annotated[
            int | None, typer.Option("--inference-batch-size", min=1)
        ] = None,
        score_block_size: Annotated[
            int | None, typer.Option("--score-block-size", min=1)
        ] = None,
        worker_timeout_seconds: Annotated[
            int | None, typer.Option("--worker-timeout-seconds", min=1)
        ] = None,
        device: Annotated[Device | None, typer.Option("--device")] = None,
        offline: Annotated[bool | None, typer.Option("--offline/--no-offline")] = None,
        resume: Annotated[bool | None, typer.Option("--resume/--no-resume")] = None,
        allow_partial: Annotated[
            bool | None, typer.Option("--allow-partial/--no-allow-partial")
        ] = None,
        dataset_root: Annotated[Path | None, typer.Option("--dataset-root")] = None,
        nist_root: Annotated[Path | None, typer.Option("--nist-root")] = None,
        manifest: Annotated[Path | None, typer.Option("--manifest")] = None,
        errata: Annotated[Path | None, typer.Option("--errata")] = None,
        archive: Annotated[Path | None, typer.Option("--archive")] = None,
        fvc_url: Annotated[str | None, typer.Option("--fvc-url")] = None,
        nbis_bin_dir: Annotated[Path | None, typer.Option("--nbis-bin-dir")] = None,
        checkpoint: Annotated[Path | None, typer.Option("--checkpoint")] = None,
        source_dir: Annotated[Path | None, typer.Option("--source-dir")] = None,
        nbis_archive: Annotated[Path | None, typer.Option("--nbis-archive")] = None,
        verify_sample: Annotated[
            bool | None, typer.Option("--verify-sample/--no-verify-sample")
        ] = None,
        a_device: Annotated[str | None, typer.Option("--a-device")] = None,
        b_device: Annotated[str | None, typer.Option("--b-device")] = None,
    ) -> None:
        try:
            if dataset_root is not None and nist_root is not None:
                if (
                    dataset_root.expanduser().resolve()
                    != nist_root.expanduser().resolve()
                ):
                    raise ConfigError(
                        "--dataset-root and --nist-root conflict; supply one root"
                    )
            root = dataset_root if dataset_root is not None else nist_root
            overrides = {
                "dataset": {
                    "name": dataset,
                    "root": root,
                    "manifest": manifest,
                    "errata": errata,
                    "a_device": a_device,
                    "b_device": b_device,
                },
                "protocol": {"seed": seed},
                "runtime": {
                    "work_dir": work_dir,
                    "workers": workers,
                    "inference_batch_size": inference_batch_size,
                    "score_block_size": score_block_size,
                    "worker_timeout_seconds": worker_timeout_seconds,
                    "device": device,
                    "offline": offline,
                    "resume": resume,
                    "allow_partial": allow_partial,
                },
                "resources": {
                    "archive": archive,
                    "nbis_archive": nbis_archive,
                    "verify_sample": verify_sample,
                    "fvc_url": fvc_url,
                    "nbis_bin_dir": nbis_bin_dir,
                    "checkpoint": checkpoint,
                    "source_dir": source_dir,
                },
            }
            explicit: dict[str, object] = {}
            for key, values in overrides.items():
                supplied = {
                    field: value for field, value in values.items() if value is not None
                }
                if supplied:
                    explicit[key] = supplied
            if backend is not None:
                explicit["backends"] = (
                    ["nbis", "deepprint"] if backend == "all" else [backend]
                )
            if action != "run" and (run_dir is not None or analysis_dir is not None):
                raise ConfigError("Run/analysis selectors apply only to run")
            if action == "run" and run_dir is not None and config is None:
                config = run_dir.expanduser() / "config.resolved.yaml"
            backend_action = action in {"bootstrap", "doctor"}
            resolved = resolve_config(
                config,
                explicit,
                require_dataset=not backend_action and run_dir is None,
                backend_defaults=["nbis", "deepprint"] if backend_action else None,
            )
            if action == "validate":
                typer.echo(serialize_config(resolved), nl=False)
            elif action == "init":
                result = initialize_workspace(resolved)
                status = "Initialized" if result.changed else "Unchanged"
                typer.echo(
                    f"{status} workspace: {result.work_dir}\nConfiguration: {result.snapshot_path}"
                )
            elif action == "run":
                from fplink.experiment import RunOptions, run_experiment

                result = run_experiment(
                    resolved, RunOptions(run_dir=run_dir, analysis_dir=analysis_dir)
                )
                typer.echo(json.dumps(result, indent=2))
                if not result["successful"]:
                    raise typer.Exit(1)
            elif action == "prepare":
                from fplink.protocol.enrollment import prepare_run

                typer.echo(json.dumps(prepare_run(resolved), indent=2))
            elif action == "datasets inspect":
                from fplink.datasets.preparation import inspect_dataset

                result = inspect_dataset(resolved)
                typer.echo(json.dumps(result, indent=2))
                if not result["successful"]:
                    raise typer.Exit(1)
            elif action in {"bootstrap", "doctor", "fetch"}:
                from fplink.resources import bootstrap, fetch_fvc, inspect_backends

                if action == "fetch":
                    result = fetch_fvc(resolved)
                    typer.echo(result.model_dump_json(indent=2))
                else:
                    result = (
                        bootstrap(resolved)
                        if action == "bootstrap"
                        else inspect_backends(resolved)
                    )
                    typer.echo(result.model_dump_json(indent=2))
                    if not result.successful:
                        raise typer.Exit(1)
            else:
                not_implemented(action)
        except ConfigError as exc:
            typer.echo(f"Configuration error: {exc}", err=True)
            raise typer.Exit(2) from exc
        except ResourceError as exc:
            typer.echo(f"Resource error: {exc}", err=True)
            raise typer.Exit(1) from exc
        except (OSError, ValueError) as exc:
            typer.echo(f"Operation failed: {exc}", err=True)
            raise typer.Exit(1) from exc
        except WorkspaceError as exc:
            typer.echo(f"Workspace error: {exc}", err=True)
            raise typer.Exit(1) from exc

    return command


config_app.command(
    "validate", help="Print validated settings; make no filesystem changes."
)(configuration_command("validate"))
workspace_app.command(
    "init", help="Create workspace folders and preserve a resolved-config snapshot."
)(configuration_command("init"))
for name in ("run",):
    app.command(name, help="Run the complete configured linkage experiment.")(
        configuration_command(name)
    )
app.command("prepare", help="Freeze configured cohorts and private enrollment intent.")(
    configuration_command("prepare")
)
datasets_app.command(
    "fetch", help="Acquire/validate public FVC DB1_B or import local assets."
)(configuration_command("fetch"))
datasets_app.command(
    "inspect", help="Inventory configured captures and record explicit rejections."
)(configuration_command("datasets inspect"))
app.command(
    "bootstrap",
    help="Prepare independent backend resources; optionally verify a real sample.",
)(configuration_command("bootstrap"))
app.command("doctor", help="Read-only local backend checks; never fetch or install.")(
    configuration_command("doctor")
)


def stage_result(action):
    from pydantic import ValidationError

    try:
        result = action()
        typer.echo(json.dumps(result, indent=2))
        if not result.get("successful", True):
            raise typer.Exit(1)
    except (ConfigError, ValidationError) as exc:
        typer.echo(f"Configuration error: {exc}", err=True)
        raise typer.Exit(2) from exc
    except (ResourceError, OSError, ValueError) as exc:
        typer.echo(f"Stage error: {exc}", err=True)
        raise typer.Exit(1) from exc


@app.command("calibrate")
def calibrate(
    run_dir: Annotated[Path, typer.Option("--run-dir")],
    backend: Annotated[BackendSelection, typer.Option("--backend")] = "nbis",
    method: Annotated[
        Literal["search_fpir", "fixed"] | None, typer.Option("--method")
    ] = None,
    target_fpir: Annotated[
        float | None, typer.Option("--target-fpir", min=0, max=1)
    ] = None,
    fixed_threshold: Annotated[float | None, typer.Option("--fixed-threshold")] = None,
    nbis_bin_dir: Annotated[Path | None, typer.Option("--nbis-bin-dir")] = None,
    score_block_size: Annotated[
        int | None, typer.Option("--score-block-size", min=1)
    ] = None,
    workers: Annotated[int | None, typer.Option("--workers", min=1)] = None,
    device: Annotated[Device | None, typer.Option("--device")] = None,
    offline: Annotated[bool | None, typer.Option("--offline/--no-offline")] = None,
    resume: Annotated[bool, typer.Option("--resume/--no-resume")] = False,
    analysis_dir: Annotated[Path | None, typer.Option("--analysis-dir")] = None,
    config: Annotated[Path | None, typer.Option("--config")] = None,
):
    """Fit calibration-only search policy and publish a separate ready package."""
    from fplink.protocol.calibration import CalibrationOptions, calibrate_run

    def execute():
        if backend == "all":
            raise ConfigError("Select one backend for a staged command")
        return calibrate_run(
            run_dir.expanduser(),
            CalibrationOptions(
                method=method,
                target_fpir=target_fpir,
                fixed_threshold=fixed_threshold,
                nbis_bin_dir=nbis_bin_dir,
                score_block_size=score_block_size,
                workers=workers,
                device=device,
                offline=offline,
                resume=resume,
                analysis_dir=analysis_dir,
                config=config,
            ),
            backend=backend,
        )

    stage_result(execute)


@app.command("extract")
def extract(
    run_dir: Annotated[Path, typer.Option("--run-dir")],
    backend: Annotated[BackendSelection, typer.Option("--backend")] = "nbis",
    offline: Annotated[bool | None, typer.Option("--offline/--no-offline")] = None,
    resume: Annotated[bool | None, typer.Option("--resume/--no-resume")] = None,
    workers: Annotated[int | None, typer.Option("--workers", min=1)] = None,
    device: Annotated[Device | None, typer.Option("--device")] = None,
    inference_batch_size: Annotated[
        int | None, typer.Option("--inference-batch-size", min=1)
    ] = None,
    score_block_size: Annotated[
        int | None, typer.Option("--score-block-size", min=1)
    ] = None,
    worker_timeout_seconds: Annotated[
        int | None, typer.Option("--worker-timeout-seconds", min=1)
    ] = None,
) -> None:
    """Enroll frozen slots with the selected backend; preserve failures."""
    from fplink.protocol.enrollment import ExtractionOverrides, extract_run

    try:
        if backend == "all":
            raise ConfigError("Select one backend for a staged command")
        result = extract_run(
            run_dir.expanduser(),
            ExtractionOverrides(
                offline=offline,
                resume=resume,
                workers=workers,
                device=device,
                inference_batch_size=inference_batch_size,
                score_block_size=score_block_size,
                worker_timeout_seconds=worker_timeout_seconds,
            ),
            backend=backend,
        )
        typer.echo(json.dumps(result, indent=2))
        if not result["successful"]:
            raise typer.Exit(1)
    except ConfigError as exc:
        typer.echo(f"Configuration error: {exc}", err=True)
        raise typer.Exit(2) from exc
    except (ResourceError, OSError, ValueError) as exc:
        typer.echo(f"Enrollment error: {exc}", err=True)
        raise typer.Exit(1) from exc


@app.command()
def link(
    attack_dir: Annotated[Path, typer.Option("--attack-dir")],
    output: Annotated[Path, typer.Option("--output")],
    nbis_bin_dir: Annotated[Path | None, typer.Option("--nbis-bin-dir")] = None,
    score_block_size: Annotated[
        int | None, typer.Option("--score-block-size", min=1)
    ] = None,
    workers: Annotated[int, typer.Option("--workers", min=1)] = 4,
    offline: Annotated[bool, typer.Option("--offline/--no-offline")] = True,
    resume: Annotated[bool, typer.Option("--resume/--no-resume")] = False,
):
    """Link a finalized package using templates and compatible scoring software."""
    from fplink.protocol.linkage import LinkRuntime, link_package

    stage_result(
        lambda: link_package(
            attack_dir.expanduser(),
            output.expanduser(),
            LinkRuntime(
                nbis_bin_dir=nbis_bin_dir,
                score_block_size=score_block_size or 256,
                workers=workers,
                offline=offline,
                resume=resume,
            ),
        )
    )


@app.command()
def evaluate(
    run_dir: Annotated[Path, typer.Option("--run-dir")],
    predictions: Annotated[Path, typer.Option("--predictions")],
    analysis_dir: Annotated[Path | None, typer.Option("--analysis-dir")] = None,
    resume: Annotated[bool, typer.Option("--resume/--no-resume")] = False,
):
    """Evaluate actual bound predictions against separate intended test truth."""
    from fplink.protocol.evaluation import evaluate_run

    stage_result(
        lambda: evaluate_run(
            run_dir.expanduser(), predictions.expanduser(), analysis_dir, resume=resume
        )
    )


@app.command()
def report(
    run_dir: Annotated[Path, typer.Option("--run-dir")],
    analysis_dir: Annotated[Path | None, typer.Option("--analysis-dir")] = None,
    evaluation_dir: Annotated[Path | None, typer.Option("--evaluation-dir")] = None,
    resume: Annotated[bool, typer.Option("--resume/--no-resume")] = False,
):
    """Generate aggregate metrics/limitations and headless diagnostic plots."""
    from fplink.reporting import report_run

    stage_result(
        lambda: report_run(
            run_dir.expanduser(),
            analysis_dir,
            evaluation_dir=evaluation_dir,
            resume=resume,
        )
    )


@datasets_app.command("unpack-local")
def unpack_local(
    archive: Annotated[Path, typer.Option("--archive")],
    output: Annotated[Path, typer.Option("--output")],
    max_expanded_bytes: Annotated[int, typer.Option("--max-expanded-bytes", min=1)] = 4
    * 1024**3,
    expected_sha256: Annotated[str | None, typer.Option("--expected-sha256")] = None,
) -> None:
    """Safely unpack an approved local archive into a fresh separate directory."""
    from fplink.datasets.local_import import unpack

    try:
        typer.echo(
            json.dumps(
                unpack(archive, output, max_expanded_bytes, expected_sha256), indent=2
            )
        )
    except (ResourceError, OSError, ValueError) as exc:
        typer.echo(f"Local import failed: {exc}", err=True)
        raise typer.Exit(1) from exc


@app.command("compare")
def compare(
    run_dir: Annotated[Path, typer.Option("--run-dir")],
    nbis_analysis_dir: Annotated[Path, typer.Option("--nbis-analysis-dir")],
    deepprint_analysis_dir: Annotated[Path, typer.Option("--deepprint-analysis-dir")],
    output: Annotated[Path, typer.Option("--output")],
    resume: Annotated[bool, typer.Option("--resume")] = False,
):
    """Compare sealed analyses on original and common-successful support."""
    from fplink.protocol.comparison import compare_analyses

    stage_result(
        lambda: compare_analyses(
            run_dir, nbis_analysis_dir, deepprint_analysis_dir, output, resume=resume
        )
    )


@app.command("diagnose-branches")
def diagnose_branches_command(
    run_dir: Annotated[Path, typer.Option("--run-dir")],
    analysis_dir: Annotated[Path, typer.Option("--analysis-dir")],
    output: Annotated[Path, typer.Option("--output")],
):
    """Write private exploratory texture/minutiae diagnostics from templates."""
    from fplink.research_diagnostics import diagnose_branches

    stage_result(lambda: diagnose_branches(run_dir, analysis_dir, output))


@app.command("study-calibrate")
def study_calibrate_command(
    run_dir: Annotated[Path, typer.Option("--run-dir")],
    declaration: Annotated[Path, typer.Option("--declaration")],
    selection: Annotated[Path, typer.Option("--selection")],
    output: Annotated[Path, typer.Option("--output")],
):
    """Seal research calibration before any held-out template extraction."""
    from fplink.research_study import precalibrate_study

    stage_result(lambda: precalibrate_study(run_dir, declaration, selection, output))


@app.command("study-final")
def study_final_command(
    run_dir: Annotated[Path, typer.Option("--run-dir")],
    preliminary: Annotated[Path, typer.Option("--preliminary")],
    output: Annotated[Path, typer.Option("--output")],
):
    """Evaluate the reserved cohort once under its already sealed policy."""
    from fplink.research_study import complete_study

    stage_result(lambda: complete_study(run_dir, preliminary, output))


@app.command("protect-deepprint")
def protect_deepprint_command(
    run_dir: Annotated[Path, typer.Option("--run-dir")],
    analysis_dir: Annotated[Path, typer.Option("--analysis-dir")],
    baseline_link: Annotated[Path, typer.Option("--baseline-link")],
    output: Annotated[Path, typer.Option("--output")],
    resume: Annotated[bool, typer.Option("--resume")] = False,
):
    """Run section 3.9 after the original unprotected DeepPrint linkage."""
    from fplink.protection import protection_experiment

    stage_result(
        lambda: protection_experiment(
            run_dir, analysis_dir, baseline_link, output, resume=resume
        )
    )


@app.command("iom-deepprint")
def iom_deepprint_command(
    run_dir: Annotated[Path, typer.Option("--run-dir")],
    analysis_dir: Annotated[Path, typer.Option("--analysis-dir")],
    output: Annotated[Path, typer.Option("--output")],
    resume: Annotated[bool, typer.Option("--resume")] = False,
):
    """Run GRP-IoM linkage on original DeepPrint embeddings."""
    from fplink.iom import iom_experiment

    stage_result(lambda: iom_experiment(run_dir, analysis_dir, output, resume=resume))
