"""Tests for the Meson check."""

from __future__ import annotations

import subprocess

from win_dev_doctor.checks import meson
from win_dev_doctor.models import Status

VERSION = "1.7.0"


def test_missing_meson_is_information(monkeypatch) -> None:
    monkeypatch.setattr(meson.shutil, "which", lambda binary: None)

    def fail_if_called(*args, **kwargs):
        raise AssertionError("subprocess.run should not be called when meson is missing")

    monkeypatch.setattr(meson.subprocess, "run", fail_if_called)

    result = meson.MesonCheck().run()

    assert result.status is Status.INFO
    assert "not installed" in result.summary


def test_installed_meson_reports_version(monkeypatch) -> None:
    monkeypatch.setattr(meson.shutil, "which", lambda binary: f"/usr/bin/{binary}")

    class Proc:
        returncode = 0
        stdout = f"{VERSION}\n"
        stderr = ""

    def run(args, **kwargs):
        assert args == ["meson", "--version"]
        return Proc()

    monkeypatch.setattr(meson.subprocess, "run", run)

    result = meson.MesonCheck().run()

    assert result.status is Status.OK
    assert VERSION in result.summary


def test_empty_version_output_warns(monkeypatch) -> None:
    monkeypatch.setattr(meson.shutil, "which", lambda binary: f"/usr/bin/{binary}")

    class Proc:
        returncode = 0
        stdout = "   \n"
        stderr = ""

    monkeypatch.setattr(meson.subprocess, "run", lambda *args, **kwargs: Proc())

    result = meson.MesonCheck().run()

    assert result.status is Status.WARN
    assert "could not be read" in result.summary


def test_nonzero_exit_warns(monkeypatch) -> None:
    monkeypatch.setattr(meson.shutil, "which", lambda binary: f"/usr/bin/{binary}")

    class Proc:
        returncode = 1
        stdout = ""
        stderr = "error"

    monkeypatch.setattr(meson.subprocess, "run", lambda *args, **kwargs: Proc())

    result = meson.MesonCheck().run()

    assert result.status is Status.WARN
    assert "could not be read" in result.summary


def test_version_reads_first_output_line(monkeypatch) -> None:
    class Proc:
        returncode = 0
        stdout = f"{VERSION}\nextra line\n"
        stderr = ""

    def run(args, **kwargs):
        assert args == ["meson", "--version"]
        return Proc()

    monkeypatch.setattr(meson.subprocess, "run", run)

    assert meson._meson_version() == VERSION


def test_version_is_none_when_meson_cannot_start(monkeypatch) -> None:
    def fail(*args, **kwargs):
        raise OSError("not found")

    monkeypatch.setattr(meson.subprocess, "run", fail)

    assert meson._meson_version() is None


def test_version_is_none_on_timeout(monkeypatch) -> None:
    def fail(*args, **kwargs):
        raise subprocess.TimeoutExpired(cmd=["meson", "--version"], timeout=3)

    monkeypatch.setattr(meson.subprocess, "run", fail)

    assert meson._meson_version() is None


def test_check_is_discovered() -> None:
    from win_dev_doctor.registry import discover_checks

    assert "meson" in {check.id for check in discover_checks()}
