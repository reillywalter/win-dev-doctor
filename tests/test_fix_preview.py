"""Tests for the PowerShell preview from `wdd fix --dry-run --all`."""

from __future__ import annotations

import re

import pytest
from typer.testing import CliRunner

from win_dev_doctor import cli
from win_dev_doctor.models import BaseCheck, CheckResult, Status

runner = CliRunner()
_ANSI_RE = re.compile(r"\x1b\[[0-9;]*m")


class StubCheck(BaseCheck):
    def __init__(self, check_id: str, status: Status, hint: str | None = None) -> None:
        self.id = check_id
        self.result = CheckResult(check_id, check_id, self.category, status, "Summary", fix_hint=hint)

    def run(self) -> CheckResult:
        return self.result


def test_fix_preview_prints_commands_and_comments_without_running_fixes(monkeypatch) -> None:
    def discover(*, include_deep: bool) -> list[BaseCheck]:
        assert include_deep
        return [
            StubCheck("ok-check", Status.OK, "Healthy check hint"),
            StubCheck("warn-check", Status.WARN, "Warning hint"),
            StubCheck("path-length", Status.FAIL, "Run `wdd fix --dry-run`, then `wdd fix`."),
            StubCheck("manual-check", Status.FAIL, "Open settings.\r\nReview `Get-Item settings.json`."),
            StubCheck("no-hint-check", Status.FAIL),
        ]

    def unexpected_action(*args, **kwargs) -> None:
        pytest.fail("The preview must not apply a fix or launch a remediation command")

    monkeypatch.setattr(cli, "discover_checks", discover)
    monkeypatch.setattr(cli, "_run_fix_flow", unexpected_action)
    monkeypatch.setattr(cli.subprocess, "run", unexpected_action)
    result = runner.invoke(cli.app, ["fix", "--dry-run", "--all"])

    assert result.exit_code == 0, result.output
    lines = result.output.splitlines()
    assert [line for line in lines if line and not line.startswith("#")] == [
        "wdd fix --dry-run",
        "wdd fix",
    ]
    assert "# manual-check: Open settings." in lines
    assert "# Review `Get-Item settings.json`." in lines
    assert "# no-hint-check: No fix hint available." in lines
    assert "Healthy check hint" not in result.output
    assert "Warning hint" not in result.output


def test_fix_preview_reports_no_failures(monkeypatch) -> None:
    monkeypatch.setattr(cli, "discover_checks", lambda **_: [StubCheck("healthy", Status.OK)])

    result = runner.invoke(cli.app, ["fix", "--all", "--dry-run"])

    assert result.exit_code == 0, result.output
    assert "# No failing checks found." in result.output.splitlines()


@pytest.mark.parametrize(
    ("options", "message"),
    [
        ([], "Requires --dry-run."),
        (["--dry-run", "--yes"], "without other fix options"),
        (["--dry-run", "--rollback"], "without other fix options"),
        (["--dry-run", "--only", "path"], "without other fix options"),
    ],
)
def test_fix_preview_rejects_invalid_options(monkeypatch, options, message) -> None:
    def unexpected_preview() -> None:
        pytest.fail("Invalid options must be rejected before collecting the preview")

    monkeypatch.setattr(cli, "_print_fix_preview", unexpected_preview)

    result = runner.invoke(cli.app, ["fix", "--all", *options])

    assert result.exit_code == 2, result.output
    plain = " ".join(_ANSI_RE.sub("", result.output).split())
    assert message in plain
