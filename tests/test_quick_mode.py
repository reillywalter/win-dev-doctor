"""Tests for `wdd check --quick` and `wdd doctor --quick` fast mode."""

from __future__ import annotations

import json
import re

from typer.testing import CliRunner

from win_dev_doctor.cli import app
from win_dev_doctor.models import BaseCheck, CheckResult, Status, is_slow_check

runner = CliRunner()
_ANSI_RE = re.compile(r"\x1b\[[0-9;]*m")


class _FastCheck(BaseCheck):
    id = "fast-local"
    name = "Fast Local"
    category = "environment"

    def run(self) -> CheckResult:
        return CheckResult(
            check_id=self.id,
            name=self.name,
            category=self.category,
            status=Status.OK,
            summary="fast ok",
        )


class _SlowCheck(BaseCheck):
    id = "docker"
    name = "Docker"
    category = "toolchain"

    def run(self) -> CheckResult:
        return CheckResult(
            check_id=self.id,
            name=self.name,
            category=self.category,
            status=Status.OK,
            summary="docker ok",
        )


class _CustomSlowCheck(BaseCheck):
    id = "custom-net"
    name = "Custom Net"
    category = "runtime"
    slow = True

    def run(self) -> CheckResult:
        return CheckResult(
            check_id=self.id,
            name=self.name,
            category=self.category,
            status=Status.OK,
            summary="net ok",
        )


class _DeepCheck(BaseCheck):
    id = "recent-crashes"
    name = "Recent Crashes"
    category = "windows"
    deep = True

    def run(self) -> CheckResult:
        return CheckResult(
            check_id=self.id,
            name=self.name,
            category=self.category,
            status=Status.OK,
            summary="crashes ok",
        )


def test_is_slow_check_identifies_slow_vm_network_and_deep_checks():
    assert not is_slow_check(_FastCheck())
    assert is_slow_check(_SlowCheck())
    assert is_slow_check(_CustomSlowCheck())
    assert is_slow_check(_DeepCheck())


def test_check_quick_skips_slow_checks(monkeypatch):
    monkeypatch.setattr(
        "win_dev_doctor.cli.discover_checks",
        lambda selected=None, include_deep=False: [_FastCheck(), _SlowCheck(), _CustomSlowCheck()],
    )
    result = runner.invoke(app, ["check", "--quick", "--json"])
    assert result.exit_code == 0, result.output
    data = json.loads(result.output)
    assert [row["id"] for row in data] == ["fast-local"]


def test_doctor_quick_alias_works(monkeypatch):
    monkeypatch.setattr(
        "win_dev_doctor.cli.discover_checks",
        lambda selected=None, include_deep=False: [_FastCheck(), _SlowCheck()],
    )
    result = runner.invoke(app, ["doctor", "--quick", "--json"])
    assert result.exit_code == 0, result.output
    data = json.loads(result.output)
    assert [row["id"] for row in data] == ["fast-local"]


def test_quick_and_deep_conflict():
    result = runner.invoke(app, ["check", "--quick", "--deep"])
    assert result.exit_code != 0
    plain = " ".join(_ANSI_RE.sub("", result.output).split())
    assert "Choose either --quick or --deep." in plain


def test_quick_exits_when_all_selected_checks_are_slow(monkeypatch):
    monkeypatch.setattr(
        "win_dev_doctor.cli.discover_checks",
        lambda selected=None, include_deep=False: [_SlowCheck()],
    )
    result = runner.invoke(app, ["doctor", "--quick"])
    assert result.exit_code == 1
    assert "No matching checks found" in result.output
