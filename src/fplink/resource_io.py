"""Bounded resource I/O. Files are staged and validated before publication."""

from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import signal
import stat
import subprocess
import tarfile
import tempfile
import time
import urllib.error
import urllib.parse
import urllib.request
import zipfile
from pathlib import Path, PurePosixPath
from typing import Any, cast

from fplink.errors import ResourceError

CHUNK = 1024 * 1024
MAX_BYTES = 4 * 1024**3
MAX_MEMBERS = 20000


def redact(text: str) -> str:
    """Do not persist child-output URLs with credentials or access parameters."""

    def clean(match: re.Match[str]) -> str:
        parts = urllib.parse.urlsplit(match.group())
        host = parts.hostname or "redacted"
        return urllib.parse.urlunsplit((parts.scheme, host, parts.path, "", ""))

    text = re.sub(r'https?://[^\s<>"\']+', clean, text)
    return re.sub(
        r"(?i)(token|password|authorization|secret)\s*[:=]\s*\S+",
        r"\1=[redacted]",
        text,
    )


def digest(path: Path) -> str:
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def manifest(path: Path) -> dict[str, str]:
    if path.is_symlink():
        raise ResourceError(f"Resource must not be a symlink: {path}")
    if path.is_file():
        return {".": digest(path)}
    if not path.is_dir():
        raise ResourceError(f"Resource missing: {path}")
    result = {}
    for child in sorted(path.rglob("*")):
        relative = child.relative_to(path)
        if any(part in {".git", "__pycache__"} for part in relative.parts):
            continue
        if child.is_symlink():
            raise ResourceError(f"Resource contains a symlink: {child}")
        if child.is_file():
            if len(result) >= 50000:
                raise ResourceError("Resource file-count limit exceeded")
            result[str(relative)] = digest(child)
        elif not child.is_dir():
            raise ResourceError("Resource contains a special file")
    if not result:
        raise ResourceError(f"Empty resource: {path}")
    return result


def fingerprint(value: Any) -> str:
    return hashlib.sha256(json.dumps(value, sort_keys=True).encode()).hexdigest()


def safe_path(root: Path, path: Path) -> Path:
    """Validate containment and every existing path component before writes."""
    root = root.absolute()
    path = path.absolute()
    if not path.is_relative_to(root) or ".." in path.relative_to(root).parts:
        raise ResourceError(f"Path escapes workspace: {path}")
    if root.is_symlink():
        raise ResourceError("Workspace root must not be a symlink")
    current = root
    for part in path.relative_to(root).parts:
        current /= part
        if current.is_symlink():
            raise ResourceError(f"Managed path must not be a symlink: {current}")
    return path


def atomic_json(path: Path, value: Any) -> None:
    if path.is_symlink():
        raise ResourceError(f"Refusing symlink: {path}")
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="w", encoding="utf-8", dir=path.parent, delete=False
        ) as stream:
            temporary = Path(stream.name)
            json.dump(value, stream, indent=2, sort_keys=True)
            stream.write("\n")
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temporary, path)
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)


def reject_html(path: Path) -> None:
    with path.open("rb") as stream:
        header = stream.read(1024).lstrip().lower()
    if not header or any(
        tag in header for tag in (b"<!doctype html", b"<html", b"<form")
    ):
        raise ResourceError(
            "Empty asset or HTML login/error page; provide a local validated asset"
        )


def download(
    url: str,
    destination: Path,
    *,
    offline: bool,
    attempts: int = 3,
    timeout: float = 30,
    deadline: float = 900,
    max_bytes: int = MAX_BYTES,
) -> None:
    if offline:
        raise ResourceError(
            "Offline: missing resource; provide a local archive/checkpoint or populate cache online"
        )
    if urllib.parse.urlsplit(url).scheme not in {"http", "https"}:
        raise ResourceError("Only HTTP(S) resource URLs are supported")
    part = destination.with_name(destination.name + ".part")
    destination.parent.mkdir(parents=True, exist_ok=True)
    started = time.monotonic()
    for attempt in range(attempts):
        try:
            request = urllib.request.Request(
                url,
                headers={"User-Agent": "Mozilla/5.0 (fplink research resource client)"},
            )
            with (
                urllib.request.urlopen(request, timeout=timeout) as response,
                part.open("wb") as stream,
            ):
                if urllib.parse.urlsplit(response.geturl()).scheme not in {
                    "http",
                    "https",
                }:
                    raise ResourceError("Unsafe download redirect")
                count = 0
                while data := response.read(CHUNK):
                    count += len(data)
                    if count > max_bytes or time.monotonic() - started > deadline:
                        raise ResourceError(
                            "Resource transfer size/time limit exceeded"
                        )
                    stream.write(data)
                expected = response.headers.get("Content-Length")
                if expected is not None and count != int(expected):
                    raise ResourceError("Incomplete resource transfer")
            reject_html(part)
            os.replace(part, destination)
            return
        except (OSError, ValueError, ResourceError) as exc:
            part.unlink(missing_ok=True)
            if (
                isinstance(exc, ResourceError)
                or attempt + 1 == attempts
                or time.monotonic() - started > deadline
            ):
                raise ResourceError(
                    f"Download failed: {redact(str(exc))}; use a local import"
                ) from exc
            time.sleep(min(2**attempt, 4))


def extract_archive(
    archive: Path, destination: Path, *, max_bytes: int = MAX_BYTES
) -> None:
    """Preflight every member; never use extractall on untrusted archives."""
    if isinstance(max_bytes, bool) or max_bytes <= 0:
        raise ResourceError("Expansion budget must be positive")
    reject_html(archive)
    members: list[tuple[Any, Path, bool, int, bool]] = []
    try:
        if zipfile.is_zipfile(archive):
            container: Any = zipfile.ZipFile(archive)
            zipped = True
            entries = cast(list[Any], container.infolist())
        elif tarfile.is_tarfile(archive):
            container = tarfile.open(archive)
            zipped = False
            entries = cast(list[Any], container.getmembers())
        else:
            raise ResourceError("Unsupported or corrupt archive (expected ZIP or tar)")
        with container:
            total = 0
            seen: dict[Path, bool] = {}
            parents_with_children: set[Path] = set()
            for item in entries:
                name = item.filename if zipped else item.name
                pure = PurePosixPath(name)
                if (
                    pure.is_absolute()
                    or ".." in pure.parts
                    or "\\" in name
                    or ":" in name
                ):
                    raise ResourceError("Unsafe archive member path")
                target = destination.joinpath(*pure.parts)
                directory = item.is_dir() if zipped else item.isdir()
                mode = (item.external_attr >> 16) if zipped else item.mode
                kind = stat.S_IFMT(mode)
                if zipped:
                    if kind not in {0, stat.S_IFREG, stat.S_IFDIR}:
                        raise ResourceError("Archive links/special files are forbidden")
                elif not (item.isfile() or directory):
                    raise ResourceError("Archive links/special files are forbidden")
                size = item.file_size if zipped else item.size
                total += size
                if len(members) >= MAX_MEMBERS or total > max_bytes or size > max_bytes:
                    raise ResourceError("Archive expansion limit exceeded")
                if target in seen or any(
                    parent in seen and not seen[parent] for parent in target.parents
                ):
                    raise ResourceError("Duplicate/conflicting archive destinations")
                if not directory and target in parents_with_children:
                    raise ResourceError("Conflicting archive destinations")
                seen[target] = directory
                parents_with_children.update(target.parents)
                members.append((item, target, directory, size, bool(mode & 0o111)))
            if destination.exists():
                raise ResourceError("Extraction destination must be fresh")
            destination.mkdir(parents=True)
            for item, target, directory, size, executable in members:
                if directory:
                    target.mkdir(parents=True, exist_ok=True)
                    continue
                target.parent.mkdir(parents=True, exist_ok=True)
                source = container.open(item) if zipped else container.extractfile(item)
                if source is None:
                    raise ResourceError("Archive member cannot be read")
                with source, target.open("xb") as stream:
                    shutil.copyfileobj(cast(Any, source), stream, CHUNK)
                if target.stat().st_size != size:
                    raise ResourceError("Archive member size mismatch")
                target.chmod(0o755 if executable else 0o644)
    except (OSError, ValueError, zipfile.BadZipFile, tarfile.TarError) as exc:
        raise ResourceError("Invalid archive or extraction failure") from exc


def run_checked(
    args: list[str],
    *,
    cwd: Path | None = None,
    timeout: float = 120,
    env: dict[str, str] | None = None,
    log: Path | None = None,
) -> str:
    environment = {**os.environ, "PYTHONDONTWRITEBYTECODE": "1", "PYTHONOPTIMIZE": "0"}
    if env:
        environment.update(env)
    try:
        process = subprocess.Popen(
            args,
            cwd=cwd,
            env=environment,
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            start_new_session=os.name == "posix",
        )
        try:
            stdout, stderr = process.communicate(timeout=timeout)
        except subprocess.TimeoutExpired:
            if os.name == "posix":
                os.killpg(process.pid, signal.SIGKILL)
            else:
                process.kill()
            process.communicate()
            raise
    except (OSError, subprocess.TimeoutExpired) as exc:
        raise ResourceError(
            f"Command could not execute or timed out: {Path(args[0]).name}"
        ) from exc
    output = redact(stdout + stderr)
    if log:
        with log.open("a", encoding="utf-8") as stream:
            stream.write(redact(json.dumps(args)) + "\n" + output + "\n")
    if process.returncode:
        raise ResourceError(
            f"{Path(args[0]).name} failed (exit {process.returncode}); {output[-1200:]}"
        )
    return output
