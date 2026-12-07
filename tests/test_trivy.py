"""Tests for the Trivy check."""

from __future__ import annotations

from win_dev_doctor.checks import trivy
from win_dev_doctor.models import Status

VERSION = "Version: 0.58.1"


def test_missing_trivy_is_information(monkeypatch) -> None:
    monkeypatch.setattr(trivy.shutil, "which", lambda binary: None)

    result = trivy.TrivyCheck().run()

    assert result.status is Status.INFO
    assert "not installed" in result.summary


def test_installed_trivy_reports_version(monkeypatch) -> None:
    monkeypatch.setattr(trivy.shutil, "which", lambda binary: f"/usr/bin/{binary}")
    monkeypatch.setattr(trivy, "_trivy_version", lambda: VERSION)

    result = trivy.TrivyCheck().run()

    assert result.status is Status.OK
    assert VERSION in result.summary


def test_unreadable_version_warns(monkeypatch) -> None:
    monkeypatch.setattr(trivy.shutil, "which", lambda binary: f"/usr/bin/{binary}")
    monkeypatch.setattr(trivy, "_trivy_version", lambda: None)

    result = trivy.TrivyCheck().run()

    assert result.status is Status.WARN
    assert "could not be read" in result.summary


def test_version_reads_first_output_line(monkeypatch) -> None:
    class Proc:
        returncode = 0
        stdout = f"{VERSION}\nVulnerability DB:\n  Version: 2\n"
        stderr = ""

    def run(args, **kwargs):
        assert args == ["trivy", "--version"]
        return Proc()

    monkeypatch.setattr(trivy.subprocess, "run", run)

    assert trivy._trivy_version() == VERSION


def test_version_is_none_on_nonzero_exit(monkeypatch) -> None:
    class Proc:
        returncode = 1
        stdout = ""
        stderr = "error"

    monkeypatch.setattr(trivy.subprocess, "run", lambda *args, **kwargs: Proc())

    assert trivy._trivy_version() is None


def test_version_is_none_when_trivy_cannot_start(monkeypatch) -> None:
    def fail(*args, **kwargs):
        raise OSError("not found")

    monkeypatch.setattr(trivy.subprocess, "run", fail)

    assert trivy._trivy_version() is None


def test_check_is_discovered() -> None:
    from win_dev_doctor.registry import discover_checks

    assert "trivy" in {check.id for check in discover_checks()}
