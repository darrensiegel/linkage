"""Phase 2 AC-001..003, AC-005, AC-007: asset safety and publication."""

import io
import json
import stat
import tarfile
import urllib.error
import zipfile
from pathlib import Path

import pytest

from fplink.errors import ResourceError
from fplink.resource_io import atomic_json, download, extract_archive, manifest, redact


@pytest.mark.parametrize("name", ["../escape", "/absolute", "a\\b", "C:/file"])
def test_archive_unsafe_paths(tmp_path, name):
    archive = tmp_path / "a.zip"
    with zipfile.ZipFile(archive, "w") as stream:
        stream.writestr(name, "bad")
    with pytest.raises(ResourceError):
        extract_archive(archive, tmp_path / "out")
    assert not (tmp_path / "out").exists()


def test_zip_links_and_conflicts(tmp_path):
    archive = tmp_path / "a.zip"
    info = zipfile.ZipInfo("link")
    info.external_attr = (stat.S_IFLNK | 0o777) << 16
    with zipfile.ZipFile(archive, "w") as stream:
        stream.writestr(info, "../escape")
    with pytest.raises(ResourceError):
        extract_archive(archive, tmp_path / "out")
    with zipfile.ZipFile(archive, "w") as stream:
        stream.writestr("a", "bad")
        stream.writestr("a/child", "bad")
    with pytest.raises(ResourceError):
        extract_archive(archive, tmp_path / "out")


def test_tar_special_file(tmp_path):
    archive = tmp_path / "a.tar"
    with tarfile.open(archive, "w") as stream:
        member = tarfile.TarInfo("device")
        member.type = tarfile.CHRTYPE
        stream.addfile(member)
    with pytest.raises(ResourceError):
        extract_archive(archive, tmp_path / "out")


def test_archive_preserves_safe_execute_bit(tmp_path):
    archive = tmp_path / "a.zip"
    info = zipfile.ZipInfo("configure")
    info.external_attr = (stat.S_IFREG | 0o4755) << 16
    with zipfile.ZipFile(archive, "w") as stream:
        stream.writestr(info, "#!/bin/sh\n")
    extract_archive(archive, tmp_path / "out")
    assert (tmp_path / "out/configure").stat().st_mode & 0o7777 == 0o755


def test_atomic_update_failure_preserves_prior(tmp_path, monkeypatch):
    path = tmp_path / "catalog.json"
    atomic_json(path, {"old": True})

    def fail(*args):
        raise OSError("failed replacement")

    monkeypatch.setattr("fplink.resource_io.os.replace", fail)
    with pytest.raises(OSError):
        atomic_json(path, {"new": True})
    assert json.loads(path.read_text()) == {"old": True}
    assert list(tmp_path.iterdir()) == [path]


class Response(io.BytesIO):
    headers = {}

    def geturl(self):
        return "https://example.org/asset"


def test_download_retries_and_cleans_partial(tmp_path, monkeypatch):
    calls = []

    def request(*args, **kwargs):
        calls.append(1)
        if len(calls) == 1:
            raise urllib.error.URLError("temporary failure")
        return Response(b"valid payload")

    monkeypatch.setattr("urllib.request.urlopen", request)
    monkeypatch.setattr("time.sleep", lambda _: None)
    path = tmp_path / "asset"
    download("https://example.org/asset", path, offline=False)
    assert path.read_bytes() == b"valid payload" and len(calls) == 2
    assert not path.with_suffix(".part").exists()


@pytest.mark.parametrize("payload", [b"<html>login</html>", b"", b"12345"])
def test_bad_transfer_not_published(tmp_path, monkeypatch, payload):
    monkeypatch.setattr("urllib.request.urlopen", lambda *a, **k: Response(payload))
    with pytest.raises(ResourceError):
        download("https://example.org/a", tmp_path / "a", offline=False, max_bytes=4)
    assert list(tmp_path.iterdir()) == []


def test_offline_never_calls_transport(tmp_path, monkeypatch):
    def fail(*args, **kwargs):
        pytest.fail("network attempted")

    monkeypatch.setattr("urllib.request.urlopen", fail)
    with pytest.raises(ResourceError, match="Offline"):
        download("https://example.org/a", tmp_path / "a", offline=True)
    assert not list(tmp_path.iterdir())


def test_redaction():
    text = redact(
        "https://user:password@example.org/file?token=secret authorization=private"
    )
    assert "secret" not in text and "private" not in text and "password" not in text


def test_manifest_rejects_symlinks(tmp_path):
    (tmp_path / "asset").symlink_to(Path("/etc/passwd"))
    with pytest.raises(ResourceError):
        manifest(tmp_path)


def test_safe_path_rejects_lexical_escape(tmp_path):
    from fplink.resource_io import safe_path

    with pytest.raises(ResourceError, match="escapes"):
        safe_path(tmp_path, tmp_path / ".." / "outside")


def test_subprocess_failure_and_sanitized_log(tmp_path):
    import sys

    from fplink.resource_io import run_checked

    log = tmp_path / "log.txt"
    with pytest.raises(ResourceError, match="exit 7"):
        run_checked(
            [
                sys.executable,
                "-c",
                "import sys; print('https://user:password@example.org/file?token=secret'); sys.exit(7)",
            ],
            log=log,
        )
    assert (
        "token=secret" not in log.read_text() and "user:password" not in log.read_text()
    )


def test_timeout_terminates_child_process_group(tmp_path):
    import sys
    import time

    from fplink.resource_io import run_checked

    marker = tmp_path / "child-survived"
    child = f"import time,pathlib;time.sleep(0.6);pathlib.Path({str(marker)!r}).touch()"
    parent = f"import subprocess,sys,time;subprocess.Popen([sys.executable,'-c',{child!r}]);time.sleep(5)"
    with pytest.raises(ResourceError, match="timed out"):
        run_checked([sys.executable, "-c", parent], timeout=0.1)
    time.sleep(0.8)
    assert not marker.exists()
