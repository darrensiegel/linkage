"""Official NBIS preparation and a limited two-capture feasibility check."""

from __future__ import annotations

import platform
import shutil
from pathlib import Path
from typing import Any

from PIL import Image

from fplink.config import AppConfig
from fplink.datasets.fvc import samples
from fplink.errors import ResourceBlocked, ResourceError
from fplink.resource_io import (
    atomic_json,
    digest,
    download,
    extract_archive,
    fingerprint,
    manifest,
    run_checked,
)

TOOLS = ("mindtct", "bozorth3", "cjpegl")
RECIPE = "nbis-5.0.0-without-X11-without-OPENJP2-fcommon-v1"


def check(record: dict[str, Any]) -> None:
    from fplink.resources import definitions

    if (
        record.get("recipe")
        and not record.get("source_path")
        and record.get("source_sha256") != definitions()["nbis"]["sha256"]
    ):
        raise ResourceError("NBIS resource definition changed; bootstrap again")
    directory = Path(record["paths"]["bin"])
    for name in TOOLS:
        run_checked([str(directory / name), "-version"], timeout=20)


def inspect_local(config: AppConfig) -> dict[str, Any] | None:
    if config.resources.nbis_bin_dir is None:
        return None
    directory = config.resources.nbis_bin_dir
    for name in TOOLS:
        if not (directory / name).is_file():
            raise ResourceError(f"Missing NBIS binary {name} in supplied bin directory")
    return {
        "resource": "nbis",
        "paths": {"bin": str(directory)},
        "fingerprint": fingerprint(manifest(directory)),
        "external": True,
    }


def prepare(config: AppConfig, store) -> dict[str, Any]:
    from fplink.resources import definitions, platform_info

    cached = store.cached("nbis")
    local = inspect_local(config)
    if local:
        assert config.resources.nbis_bin_dir is not None
        check(local)
        if cached and cached["paths"] == local["paths"]:
            return cached
        return store.save(
            "nbis",
            {"bin": config.resources.nbis_bin_dir},
            external=True,
            origin="local-binaries",
            version_checks={
                name: run_checked(
                    [str(config.resources.nbis_bin_dir / name), "-version"]
                )
                for name in TOOLS
            },
            platform=platform_info(),
        )
    definition = definitions()["nbis"]
    archive = config.resources.nbis_archive
    if cached and cached.get("origin") == "local-binaries" and archive is None:
        check(cached)
        return cached
    if (
        cached
        and cached.get("recipe") == RECIPE
        and cached.get("platform", {}).get("machine") == platform.machine()
        and cached.get("platform", {}).get("system") == platform.system()
        and cached.get("source_sha256")
        == (digest(archive) if archive else definition["sha256"])
    ):
        check(cached)
        return cached
    if platform.system() != "Linux":
        raise ResourceBlocked(
            "NBIS source builds are verified on Linux only; use the documented Linux container or --nbis-bin-dir"
        )
    if not shutil.which("gcc") or not shutil.which("make"):
        raise ResourceBlocked(
            "NBIS requires gcc and make; provide prerequisites yourself or use the documented compiler container/--nbis-bin-dir"
        )
    if any(character.isspace() for character in str(store.work)):
        raise ResourceBlocked(
            "NBIS makefiles require a workspace path without whitespace"
        )
    stage = store.operation_path / "nbis-source.zip"
    if archive:
        shutil.copyfile(archive, stage)
    else:
        download(definition["url"], stage, offline=config.runtime.offline)
        if digest(stage) != definition["sha256"]:
            raise ResourceError("Official NBIS archive changed; inspect it before use")
    extracted = store.operation_path / "nbis-source"
    extract_archive(stage, extracted)
    source = extracted / "Rel_5.0.0"
    rules = source / "rules.mak.src"
    if not rules.is_file() or not (source / "INSTALL_LINUX_MACOSX.txt").is_file():
        raise ResourceError("Expected official NBIS 5.0.0 source layout")
    original = rules.read_text()
    if "-O2 -w -ansi" not in original:
        raise ResourceError("NBIS compiler recipe changed; inspect source instructions")
    rules.write_text(original.replace("-O2 -w -ansi", "-O2 -fcommon -w -ansi"))
    destination = store.destination("tools", "nbis/5.0.0-" + platform.machine())
    destination.mkdir()
    log = store.operation_path / "build-nbis.log"
    commands = [
        ["sh", "setup.sh", str(destination), "--without-X11", "--without-OPENJP2"],
        ["make", "config"],
        ["make", "it"],
        ["make", "install", "LIBNBIS=no"],
    ]
    for command in commands:
        run_checked(command, cwd=source, timeout=1800, log=log)
    record = {"paths": {"bin": str(destination / "bin")}}
    check(record)
    return store.save(
        "nbis",
        {
            "bin": destination / "bin",
            "source_archive": stage,
            "notice": source / "INSTALL_LINUX_MACOSX.txt",
        },
        recipe=RECIPE,
        source_url=definition["url"] if not archive else None,
        source_path=str(archive) if archive else None,
        source_sha256=digest(stage),
        hash_authentication="observed official download; no publisher checksum available",
        commands=commands,
        patches=[
            "rules.mak.src: add -fcommon for GCC >=10 tentative-definition compatibility"
        ],
        compiler=run_checked(["gcc", "--version"]).splitlines()[0],
        platform=platform_info(),
        build_log=str(log),
    )


def verify(
    config: AppConfig, store, backend: dict[str, Any], dataset: dict[str, Any]
) -> dict[str, Any]:
    from fplink.resources import platform_info

    if config.runtime.device not in {"auto", "cpu"}:
        raise ResourceBlocked("NBIS is CPU-only; select --device cpu or auto")
    output = store.destination("cache", "feasibility/nbis")
    output.mkdir()
    binary = Path(backend["paths"]["bin"])
    inputs = samples(dataset)
    commands = []
    counts = []
    for index, path in enumerate(inputs):
        raw = output / f"sample-{index}.raw"
        with Image.open(path) as image:
            raw.write_bytes(image.tobytes())
            width, height = image.size
        conversion = [
            str(binary / "cjpegl"),
            "jpl",
            str(raw),
            "-raw_in",
            f"{width},{height},8,500",
        ]
        extraction = [
            str(binary / "mindtct"),
            str(raw.with_suffix(".jpl")),
            str(output / f"template-{index}"),
        ]
        for command in (conversion, extraction):
            run_checked(command, cwd=output, timeout=120)
            commands.append(command)
        counts.append(validate_xyt(output / f"template-{index}.xyt", width, height))
    scoring = [
        str(binary / "bozorth3"),
        str(output / "template-0.xyt"),
        str(output / "template-1.xyt"),
    ]
    try:
        score = int(run_checked(scoring, cwd=output).strip())
    except ValueError as exc:
        raise ResourceError("Invalid BOZORTH3 numeric score") from exc
    if score < 0:
        raise ResourceError("Invalid BOZORTH3 score")
    evidence = {
        "label": "feasibility only; not an accuracy estimate",
        "score": score,
        "metric": "BOZORTH3 similarity; higher is more similar",
        "minutiae_counts": counts,
        "input_sha256": [digest(path) for path in inputs],
        "commands": commands + [scoring],
        "preprocessing": "grayscale TIFF pixels -> cjpegl lossless JPEG; no resampling",
        "coordinates": "NBIS default .xyt convention; neither mindtct nor bozorth3 uses -m1",
        "backend_fingerprint": backend["fingerprint"],
        "dataset_fingerprint": dataset["fingerprint"],
        "device": config.runtime.device,
        "workers": config.runtime.workers,
        "actual_device": "cpu",
        "platform": platform_info(),
        "output_dir": str(output),
    }
    atomic_json(output / "sample.json", evidence)
    evidence["artifact_manifest"] = manifest(output)
    return evidence


# Reusable enrollment helpers retain the Phase 2 public feasibility entry points.
PREPROCESSING = "nbis-tiff-cjpegl-default-xyt-v1"


def validate_xyt(
    path: Path, width: int | None = None, height: int | None = None
) -> int:
    """AC-013, AC-014: validate a real template, never synthesize missing minutiae."""
    from fplink.resource_io import safe_path

    try:
        safe_path(Path(path.anchor), path.absolute())
        if path.stat().st_size > 1_000_000:
            raise ResourceError("Oversized XYT template")
        rows = path.read_text().splitlines()
        if len(rows) < 2:
            raise ResourceError("Insufficient XYT minutiae")
        for row in rows:
            fields = list(map(int, row.split()))
            if len(fields) != 4:
                raise ResourceError("XYT requires four integer fields")
            x, y, angle, quality = fields
            if (
                x < 0
                or y < 0
                or not 0 <= angle < 360
                or not 0 <= quality <= 100
                or (width is not None and x >= width)
                or (height is not None and y >= height)
            ):
                raise ResourceError("Invalid XYT numeric bounds")
        return len(rows)
    except (OSError, UnicodeError, ValueError) as exc:
        raise ResourceError("Unreadable or malformed XYT numeric template") from exc


class NbisBackend:
    """Real NBIS enrollment; no dependency on a run, truth, or neural environment."""

    def __init__(self, bin_dir: Path):
        self.bin_dir = bin_dir

    def fingerprint(self) -> dict:
        from fplink.resource_io import safe_path
        from fplink.resources import platform_info

        tools = {}
        for name in TOOLS:
            path = safe_path(Path(self.bin_dir.anchor), self.bin_dir.absolute() / name)
            tools[name] = {
                "sha256": digest(path),
                "version": run_checked([str(path), "-version"], timeout=20).strip(),
            }
        content = {
            "schema_version": 1,
            "recipe": PREPROCESSING,
            "tools": tools,
            "system": platform_info()["system"],
            "machine": platform_info()["machine"],
            "metric": "BOZORTH3 similarity",
            "higher_is_more_similar": True,
        }
        return {**content, "identity": fingerprint(content)}

    def extract(self, sample, output_dir: Path):
        """AC-012..015: checked conversion and extraction, private diagnostics."""
        import time

        from fplink.backends.base import ExtractionResult
        from fplink.resource_io import redact, safe_path

        started = time.monotonic()
        identity = self.fingerprint()["identity"]
        try:
            safe_path(Path(sample.path.anchor), sample.path.absolute())
            if digest(sample.path) != sample.capture.source_sha256:
                raise ResourceError("Selected source hash changed")
            output_dir.mkdir(parents=True, exist_ok=False)
            with Image.open(sample.path) as image:
                if (
                    image.mode != "L"
                    or image.size != (sample.capture.width, sample.capture.height)
                    or sample.capture.dpi != 500
                ):
                    raise ResourceError("Unexpected NBIS source geometry/DPI")
                raw = output_dir / "capture.raw"
                raw.write_bytes(image.tobytes())
            commands = [
                [
                    str(self.bin_dir / "cjpegl"),
                    "jpl",
                    str(raw),
                    "-raw_in",
                    f"{sample.capture.width},{sample.capture.height},8,500",
                ],
                [
                    str(self.bin_dir / "mindtct"),
                    str(raw.with_suffix(".jpl")),
                    str(output_dir / "template"),
                ],
            ]
            for command in commands:
                run_checked(
                    command,
                    cwd=output_dir,
                    timeout=120,
                    log=output_dir / "subprocess.log",
                )
            atomic_json(output_dir / "commands.json", {"commands": commands})
            template = output_dir / "template.xyt"
            count = validate_xyt(template, sample.capture.width, sample.capture.height)
            if digest(sample.path) != sample.capture.source_sha256:
                raise ResourceError("Selected source changed during extraction")
            if self.fingerprint()["identity"] != identity:
                raise ResourceError("NBIS tools changed during extraction")
            return ExtractionResult(
                status="success",
                source_sha256=sample.capture.source_sha256,
                backend_fingerprint=identity,
                template_sha256=digest(template),
                minutiae_count=count,
                elapsed_seconds=time.monotonic() - started,
                template_bytes=template.stat().st_size,
            )
        except (ResourceError, OSError, ValueError) as exc:
            return ExtractionResult(
                status="failed",
                source_sha256=sample.capture.source_sha256,
                backend_fingerprint=identity,
                error_code=redact(str(exc)),
                elapsed_seconds=time.monotonic() - started,
            )

    def score_matrix(self, probes, gallery, output_path: Path, *, workers: int = 1):
        from fplink.backends.scoring import score_matrix

        return score_matrix(self, probes, gallery, output_path, workers=workers)
