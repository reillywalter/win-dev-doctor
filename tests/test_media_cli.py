"""Tests for the media CLI check."""

from __future__ import annotations

from win_dev_doctor.checks import media_cli
from win_dev_doctor.models import Status

VERSIONS = {
    "ffmpeg": "ffmpeg version 7.1.1",
    "ffprobe": "ffprobe version 7.1.1",
    "magick": "Version: ImageMagick 7.1.1-47",
}


def _which_all(monkeypatch) -> None:
    monkeypatch.setattr(media_cli.shutil, "which", lambda binary: f"/usr/bin/{binary}")


def _which_none(monkeypatch) -> None:
    monkeypatch.setattr(media_cli.shutil, "which", lambda binary: None)


def _version_stub(monkeypatch, versions=None) -> None:
    versions = VERSIONS if versions is None else versions
    monkeypatch.setattr(media_cli, "_tool_version", lambda binary: versions.get(binary))


def test_missing_all_media_clis_is_information(monkeypatch) -> None:
    _which_none(monkeypatch)

    result = media_cli.MediaCliCheck().run()

    assert result.status is Status.INFO
    assert "not installed" in result.summary


def test_all_media_clis_installed_reports_versions(monkeypatch) -> None:
    _which_all(monkeypatch)
    _version_stub(monkeypatch)

    result = media_cli.MediaCliCheck().run()

    assert result.status is Status.OK
    for version in VERSIONS.values():
        assert version in result.summary


def test_partially_missing_media_clis_warns(monkeypatch) -> None:
    monkeypatch.setattr(
        media_cli.shutil,
        "which",
        lambda binary: f"/usr/bin/{binary}" if binary == "ffmpeg" else None,
    )
    _version_stub(monkeypatch)

    result = media_cli.MediaCliCheck().run()

    assert result.status is Status.WARN
    assert "ffprobe" in result.summary
    assert "magick" in result.summary
    assert VERSIONS["ffmpeg"] in result.summary


def test_unreadable_version_warns(monkeypatch) -> None:
    _which_all(monkeypatch)
    _version_stub(monkeypatch, {"ffmpeg": None, "ffprobe": VERSIONS["ffprobe"], "magick": VERSIONS["magick"]})

    result = media_cli.MediaCliCheck().run()

    assert result.status is Status.WARN
    assert "could not be read" in result.summary


def test_version_reads_first_output_line(monkeypatch) -> None:
    class Proc:
        returncode = 0
        stdout = "ffmpeg version 7.1.1\nbuilt with gcc\n"
        stderr = ""

    monkeypatch.setattr(media_cli.subprocess, "run", lambda *args, **kwargs: Proc())

    assert media_cli._tool_version("ffmpeg") == "ffmpeg version 7.1.1"


def test_version_is_none_on_nonzero_exit(monkeypatch) -> None:
    class Proc:
        returncode = 1
        stdout = ""
        stderr = "error"

    monkeypatch.setattr(media_cli.subprocess, "run", lambda *args, **kwargs: Proc())

    assert media_cli._tool_version("ffmpeg") is None


def test_version_is_none_when_tool_cannot_start(monkeypatch) -> None:
    def fail(*args, **kwargs):
        raise OSError("not found")

    monkeypatch.setattr(media_cli.subprocess, "run", fail)

    assert media_cli._tool_version("ffmpeg") is None


def test_check_is_discovered() -> None:
    from win_dev_doctor.registry import discover_checks

    assert "media-cli" in {check.id for check in discover_checks()}
