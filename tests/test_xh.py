"""Tests for the xh check."""

from __future__ import annotations

from win_dev_doctor.checks import xh_tool
from win_dev_doctor.models import Status

VERSION = "xh 0.24.1"


def test_missing_xh_is_information(monkeypatch) -> None:
    monkeypatch.setattr(xh_tool.shutil, "which", lambda binary: None)

    result = xh_tool.XhCheck().run()

    assert result.status is Status.INFO
    assert "not installed" in result.summary


def test_installed_xh_reports_version(monkeypatch) -> None:
    monkeypatch.setattr(xh_tool.shutil, "which", lambda binary: f"/usr/bin/{binary}")
    monkeypatch.setattr(xh_tool, "_xh_version", lambda: VERSION)

    result = xh_tool.XhCheck().run()

    assert result.status is Status.OK
    assert VERSION in result.summary


def test_unreadable_version_warns(monkeypatch) -> None:
    monkeypatch.setattr(xh_tool.shutil, "which", lambda binary: f"/usr/bin/{binary}")
    monkeypatch.setattr(xh_tool, "_xh_version", lambda: None)

    result = xh_tool.XhCheck().run()

    assert result.status is Status.WARN
    assert "could not be read" in result.summary


def test_version_reads_first_output_line(monkeypatch) -> None:
    class Proc:
        returncode = 0
        stdout = f"{VERSION}\n"
        stderr = ""

    monkeypatch.setattr(xh_tool.subprocess, "run", lambda *args, **kwargs: Proc())

    assert xh_tool._xh_version() == VERSION


def test_version_is_none_on_nonzero_exit(monkeypatch) -> None:
    class Proc:
        returncode = 1
        stdout = ""
        stderr = "error"

    monkeypatch.setattr(xh_tool.subprocess, "run", lambda *args, **kwargs: Proc())

    assert xh_tool._xh_version() is None


def test_version_is_none_when_xh_cannot_start(monkeypatch) -> None:
    def fail(*args, **kwargs):
        raise OSError("not found")

    monkeypatch.setattr(xh_tool.subprocess, "run", fail)

    assert xh_tool._xh_version() is None


def test_check_is_discovered() -> None:
    from win_dev_doctor.registry import discover_checks

    assert "xh" in {check.id for check in discover_checks()}
