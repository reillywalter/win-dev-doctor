"""Tests for the Scala / sbt check."""

from __future__ import annotations

import pytest

from win_dev_doctor.checks import scala_sbt
from win_dev_doctor.models import Status, check_tags


def _which(*installed: str):
    return lambda binary: f"C:/tools/{binary}.bat" if binary in installed else None


def test_missing_scala_and_sbt_is_information(monkeypatch) -> None:
    monkeypatch.setattr(scala_sbt.shutil, "which", _which())

    result = scala_sbt.ScalaSbtCheck().run()

    assert result.status is Status.INFO
    assert "not installed" in result.summary
    assert "cs setup" in result.fix_hint


@pytest.mark.parametrize(
    ("installed", "summary"),
    [
        (("scala",), "(scala)"),
        (("sbt",), "(sbt)"),
        (("scala", "sbt"), "(scala, sbt)"),
    ],
)
def test_installed_tools_are_listed_with_their_paths(monkeypatch, installed, summary) -> None:
    monkeypatch.setattr(scala_sbt.shutil, "which", _which(*installed))

    result = scala_sbt.ScalaSbtCheck().run()

    assert result.status is Status.OK
    assert result.summary.endswith(summary)
    assert result.details == [f"{cli}: C:/tools/{cli}.bat" for cli in installed]


def test_check_never_runs_a_command(monkeypatch) -> None:
    import subprocess

    def fail(*args, **kwargs):
        raise AssertionError("the check must not start a JVM")

    monkeypatch.setattr(subprocess, "run", fail)
    monkeypatch.setattr(subprocess, "Popen", fail)
    monkeypatch.setattr(scala_sbt.shutil, "which", _which("scala", "sbt"))

    assert scala_sbt.ScalaSbtCheck().run().status is Status.OK


def test_check_is_discovered_and_tagged_java() -> None:
    from win_dev_doctor.registry import discover_checks

    checks = {check.id: check for check in discover_checks()}
    assert "scala" in checks
    assert "java" in check_tags(checks["scala"])
