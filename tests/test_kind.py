"""Tests for the kind check."""

from __future__ import annotations

from win_dev_doctor.checks import kind
from win_dev_doctor.models import Status

VERSION = "kind v0.26.0 go1.23.4 linux/amd64"


def test_missing_kind_is_information(monkeypatch) -> None:
    monkeypatch.setattr(kind.shutil, "which", lambda binary: None)

    result = kind.KindCheck().run()

    assert result.status is Status.INFO
    assert "not installed" in result.summary


def test_installed_kind_reports_version(monkeypatch) -> None:
    monkeypatch.setattr(kind.shutil, "which", lambda binary: f"/usr/bin/{binary}")
    monkeypatch.setattr(kind, "_kind_version", lambda: VERSION)

    result = kind.KindCheck().run()

    assert result.status is Status.OK
    assert VERSION in result.summary


def test_unreadable_version_warns(monkeypatch) -> None:
    monkeypatch.setattr(kind.shutil, "which", lambda binary: f"/usr/bin/{binary}")
    monkeypatch.setattr(kind, "_kind_version", lambda: None)

    result = kind.KindCheck().run()

    assert result.status is Status.WARN
    assert "could not be read" in result.summary


def test_version_reads_first_output_line(monkeypatch) -> None:
    class Proc:
        returncode = 0
        stdout = f"{VERSION}\nextra line\n"
        stderr = ""

    def run(args, **kwargs):
        assert args == ["kind", "version"]
        return Proc()

    monkeypatch.setattr(kind.subprocess, "run", run)

    assert kind._kind_version() == VERSION


def test_version_is_none_on_nonzero_exit(monkeypatch) -> None:
    class Proc:
        returncode = 1
        stdout = ""
        stderr = "error"

    monkeypatch.setattr(kind.subprocess, "run", lambda *args, **kwargs: Proc())

    assert kind._kind_version() is None


def test_version_is_none_when_kind_cannot_start(monkeypatch) -> None:
    def fail(*args, **kwargs):
        raise OSError("not found")

    monkeypatch.setattr(kind.subprocess, "run", fail)

    assert kind._kind_version() is None


def test_check_is_discovered() -> None:
    from win_dev_doctor.registry import discover_checks

    assert "kind" in {check.id for check in discover_checks()}
