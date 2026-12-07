"""Tests for the age check."""

from __future__ import annotations

from win_dev_doctor.checks import age
from win_dev_doctor.models import Status

VERSION = "v1.2.1"


def test_missing_age_is_information(monkeypatch) -> None:
    monkeypatch.setattr(age.shutil, "which", lambda binary: None)

    result = age.AgeCheck().run()

    assert result.status is Status.INFO
    assert "not installed" in result.summary


def test_installed_age_reports_version(monkeypatch) -> None:
    monkeypatch.setattr(age.shutil, "which", lambda binary: f"/usr/bin/{binary}")
    monkeypatch.setattr(age, "_age_version", lambda: VERSION)

    result = age.AgeCheck().run()

    assert result.status is Status.OK
    assert VERSION in result.summary


def test_unreadable_version_warns(monkeypatch) -> None:
    monkeypatch.setattr(age.shutil, "which", lambda binary: f"/usr/bin/{binary}")
    monkeypatch.setattr(age, "_age_version", lambda: None)

    result = age.AgeCheck().run()

    assert result.status is Status.WARN
    assert "could not be read" in result.summary


def test_version_reads_first_output_line(monkeypatch) -> None:
    class Proc:
        returncode = 0
        stdout = f"{VERSION}\nextra line\n"
        stderr = ""

    def run(args, **kwargs):
        assert args == ["age", "--version"]
        return Proc()

    monkeypatch.setattr(age.subprocess, "run", run)

    assert age._age_version() == VERSION


def test_version_is_none_on_nonzero_exit(monkeypatch) -> None:
    class Proc:
        returncode = 1
        stdout = ""
        stderr = "error"

    monkeypatch.setattr(age.subprocess, "run", lambda *args, **kwargs: Proc())

    assert age._age_version() is None


def test_version_is_none_when_age_cannot_start(monkeypatch) -> None:
    def fail(*args, **kwargs):
        raise OSError("not found")

    monkeypatch.setattr(age.subprocess, "run", fail)

    assert age._age_version() is None


def test_check_is_discovered() -> None:
    from win_dev_doctor.registry import discover_checks

    assert "age" in {check.id for check in discover_checks()}
