"""Tests for CLI commands using Typer CliRunner."""

from __future__ import annotations

import json
from types import SimpleNamespace

import pytest
from typer.testing import CliRunner

from win_dev_doctor import __version__
from win_dev_doctor.cli import app
from win_dev_doctor.models import CheckResult, Status

runner = CliRunner()


def test_version_flag() -> None:
    result = runner.invoke(app, ["--version"])
    assert result.exit_code == 0
    assert "win-dev-doctor" in result.stdout


def test_version_command() -> None:
    result = runner.invoke(app, ["version"])
    assert result.exit_code == 0
    assert result.stdout.strip() == f"win-dev-doctor {__version__}"


def test_version_verbose_shows_diagnostic_details(monkeypatch) -> None:
    monkeypatch.setattr("win_dev_doctor.cli.discover_checks", lambda: [object(), object()])
    result = runner.invoke(app, ["version", "--verbose"])
    assert result.exit_code == 0
    assert "Python:" in result.stdout
    assert "Platform:" in result.stdout
    assert "Checks: 2" in result.stdout


def test_list_command() -> None:
    result = runner.invoke(app, ["list"])
    assert result.exit_code == 0
    assert "path" in result.stdout
    assert "ports" in result.stdout
    assert "caches" in result.stdout


def test_check_json_subset() -> None:
    result = runner.invoke(app, ["check", "--only", "path,long-paths", "--json"])
    assert result.exit_code == 0
    data = json.loads(result.stdout)
    assert isinstance(data, list)
    assert [item["id"] for item in data] == ["path", "long-paths"]


@pytest.mark.parametrize("json_out", [False, True])
@pytest.mark.parametrize(
    "status, expected", [(Status.OK, 0), (Status.INFO, 0), (Status.WARN, 1), (Status.FAIL, 1)]
)
def test_check_strict_exit_code(monkeypatch, json_out: bool, status: Status, expected: int) -> None:
    finding = CheckResult(
        check_id="stub", name="Stub", category="test", status=status, summary="Example finding"
    )
    check = SimpleNamespace(run=lambda: finding)
    monkeypatch.setattr("win_dev_doctor.cli.discover_checks", lambda selected: [check])

    output_args = ["--json"] if json_out else []
    strict_result = runner.invoke(app, ["check", "--strict", *output_args])
    default_result = runner.invoke(app, ["check", *output_args])

    assert strict_result.exit_code == expected
    assert default_result.exit_code == int(not json_out and status == Status.FAIL)
    if json_out:
        assert json.loads(strict_result.stdout) == [finding.to_dict()]


def test_path_json() -> None:
    result = runner.invoke(app, ["path", "--json"])
    assert result.exit_code == 0
    data = json.loads(result.stdout)
    assert "total_entries" in data
    assert "missing" in data
    assert "duplicates" in data


def test_ports_json() -> None:
    result = runner.invoke(app, ["ports", "--json"])
    assert result.exit_code == 0
    data = json.loads(result.stdout)
    assert isinstance(data, list)


def test_report_markdown(tmp_path) -> None:
    out_file = tmp_path / "doctor.md"
    result = runner.invoke(app, ["report", "--output", str(out_file)])
    assert result.exit_code == 0
    content = out_file.read_text(encoding="utf-8")
    assert "# win-dev-doctor Report" in content
    assert "| Status | Check | Summary |" in content


def test_report_html_autodetect(tmp_path) -> None:
    out_file = tmp_path / "doctor.html"
    result = runner.invoke(app, ["report", "--output", str(out_file)])
    assert result.exit_code == 0
    content = out_file.read_text(encoding="utf-8")
    assert "<!DOCTYPE html>" in content
    assert "win-dev-<span>doctor</span> report" in content


def test_setup_dry_run_explicit_client(tmp_path, monkeypatch) -> None:
    monkeypatch.chdir(tmp_path)
    result = runner.invoke(app, ["setup", "--client", "claude-code", "--dry-run"])
    assert result.exit_code == 0
    assert "added" in result.stdout
    assert not (tmp_path / ".mcp.json").exists()
