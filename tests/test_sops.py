"""Tests for the sops check."""

from __future__ import annotations

from win_dev_doctor.checks import sops
from win_dev_doctor.models import Status

VERSION = "sops 3.9.2 (latest)"


def test_missing_sops_is_information(monkeypatch) -> None:
    monkeypatch.setattr(sops.shutil, "which", lambda binary: None)

    result = sops.SopsCheck().run()

    assert result.status is Status.INFO
    assert "not installed" in result.summary


def test_installed_sops_reports_version(monkeypatch) -> None:
    monkeypatch.setattr(sops.shutil, "which", lambda binary: f"/usr/bin/{binary}")
    monkeypatch.setattr(sops, "_sops_version", lambda: VERSION)

    result = sops.SopsCheck().run()

    assert result.status is Status.OK
    assert VERSION in result.summary


def test_unreadable_version_warns(monkeypatch) -> None:
    monkeypatch.setattr(sops.shutil, "which", lambda binary: f"/usr/bin/{binary}")
    monkeypatch.setattr(sops, "_sops_version", lambda: None)

    result = sops.SopsCheck().run()

    assert result.status is Status.WARN
    assert "could not be read" in result.summary


def test_version_reads_first_output_line(monkeypatch) -> None:
    class Proc:
        returncode = 0
        stdout = f"{VERSION}\n[info] extra line\n"
        stderr = ""

    def run(args, **kwargs):
        assert args == ["sops", "--version"]
        return Proc()

    monkeypatch.setattr(sops.subprocess, "run", run)

    assert sops._sops_version() == VERSION


def test_version_is_none_on_nonzero_exit(monkeypatch) -> None:
    class Proc:
        returncode = 1
        stdout = ""
        stderr = "error"

    monkeypatch.setattr(sops.subprocess, "run", lambda *args, **kwargs: Proc())

    assert sops._sops_version() is None


def test_version_is_none_when_sops_cannot_start(monkeypatch) -> None:
    def fail(*args, **kwargs):
        raise OSError("not found")

    monkeypatch.setattr(sops.subprocess, "run", fail)

    assert sops._sops_version() is None


def test_check_is_discovered() -> None:
    from win_dev_doctor.registry import discover_checks

    assert "sops" in {check.id for check in discover_checks()}
