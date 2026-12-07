"""Tests for the Tilt check."""

from __future__ import annotations

from win_dev_doctor.checks import tilt
from win_dev_doctor.models import Status

VERSION = "v0.34.0, built 2026-01-15"


def test_missing_tilt_is_information(monkeypatch) -> None:
    monkeypatch.setattr(tilt.shutil, "which", lambda binary: None)

    result = tilt.TiltCheck().run()

    assert result.status is Status.INFO
    assert "not installed" in result.summary


def test_installed_tilt_reports_version(monkeypatch) -> None:
    monkeypatch.setattr(tilt.shutil, "which", lambda binary: f"/usr/bin/{binary}")
    monkeypatch.setattr(tilt, "_tilt_version", lambda: VERSION)

    result = tilt.TiltCheck().run()

    assert result.status is Status.OK
    assert VERSION in result.summary


def test_unreadable_version_warns(monkeypatch) -> None:
    monkeypatch.setattr(tilt.shutil, "which", lambda binary: f"/usr/bin/{binary}")
    monkeypatch.setattr(tilt, "_tilt_version", lambda: None)

    result = tilt.TiltCheck().run()

    assert result.status is Status.WARN
    assert "could not be read" in result.summary


def test_version_reads_first_output_line(monkeypatch) -> None:
    class Proc:
        returncode = 0
        stdout = f"{VERSION}\n"
        stderr = ""

    def run(args, **kwargs):
        assert args == ["tilt", "version"]
        return Proc()

    monkeypatch.setattr(tilt.subprocess, "run", run)

    assert tilt._tilt_version() == VERSION


def test_version_is_none_on_nonzero_exit(monkeypatch) -> None:
    class Proc:
        returncode = 1
        stdout = ""
        stderr = "error"

    monkeypatch.setattr(tilt.subprocess, "run", lambda *args, **kwargs: Proc())

    assert tilt._tilt_version() is None


def test_version_is_none_when_tilt_cannot_start(monkeypatch) -> None:
    def fail(*args, **kwargs):
        raise OSError("not found")

    monkeypatch.setattr(tilt.subprocess, "run", fail)

    assert tilt._tilt_version() is None


def test_check_is_discovered() -> None:
    from win_dev_doctor.registry import discover_checks

    assert "tilt" in {check.id for check in discover_checks()}
