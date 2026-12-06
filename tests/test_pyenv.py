"""Tests for the pyenv-win check."""

from __future__ import annotations

from win_dev_doctor.checks import pyenv_tool
from win_dev_doctor.models import Status

VERSION = "pyenv 3.1.1"


def test_missing_pyenv_is_information(monkeypatch) -> None:
    monkeypatch.setattr(pyenv_tool.shutil, "which", lambda binary: None)

    result = pyenv_tool.PyenvCheck().run()

    assert result.status is Status.INFO
    assert "not installed" in result.summary


def test_installed_pyenv_reports_version(monkeypatch) -> None:
    monkeypatch.setattr(pyenv_tool.shutil, "which", lambda binary: f"/usr/bin/{binary}")
    monkeypatch.setattr(pyenv_tool, "_pyenv_version", lambda: VERSION)

    result = pyenv_tool.PyenvCheck().run()

    assert result.status is Status.OK
    assert VERSION in result.summary


def test_unreadable_version_warns(monkeypatch) -> None:
    monkeypatch.setattr(pyenv_tool.shutil, "which", lambda binary: f"/usr/bin/{binary}")
    monkeypatch.setattr(pyenv_tool, "_pyenv_version", lambda: None)

    result = pyenv_tool.PyenvCheck().run()

    assert result.status is Status.WARN
    assert "could not be read" in result.summary


def test_version_reads_first_output_line(monkeypatch) -> None:
    class Proc:
        returncode = 0
        stdout = f"{VERSION}\n"
        stderr = ""

    monkeypatch.setattr(pyenv_tool.subprocess, "run", lambda *args, **kwargs: Proc())

    assert pyenv_tool._pyenv_version() == VERSION


def test_version_is_none_on_nonzero_exit(monkeypatch) -> None:
    class Proc:
        returncode = 1
        stdout = ""
        stderr = "error"

    monkeypatch.setattr(pyenv_tool.subprocess, "run", lambda *args, **kwargs: Proc())

    assert pyenv_tool._pyenv_version() is None
