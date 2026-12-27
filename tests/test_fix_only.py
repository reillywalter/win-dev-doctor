"""Tests for `wdd fix --only <check_id>`."""

from __future__ import annotations

import re

from typer.testing import CliRunner

from win_dev_doctor.cli import app

runner = CliRunner()
_ANSI_RE = re.compile(r"\x1b\[[0-9;]*m")


def test_fix_only_path_runs_only_path_fix(monkeypatch):
    captured: dict[str, object] = {}

    def fake_run_fix_flow(*, dry_run: bool, yes: bool, fix_path: bool, fix_git: bool, output) -> None:
        captured.update(dry_run=dry_run, yes=yes, fix_path=fix_path, fix_git=fix_git)

    monkeypatch.setattr("win_dev_doctor.cli._run_fix_flow", fake_run_fix_flow)

    result = runner.invoke(app, ["fix", "--only", "path", "--yes"])
    assert result.exit_code == 0, result.output
    assert captured == {"dry_run": False, "yes": True, "fix_path": True, "fix_git": False}


def test_fix_only_git_runs_only_git_fix_dry_run(monkeypatch):
    captured: dict[str, object] = {}

    def fake_run_fix_flow(*, dry_run: bool, yes: bool, fix_path: bool, fix_git: bool, output) -> None:
        captured.update(dry_run=dry_run, yes=yes, fix_path=fix_path, fix_git=fix_git)

    monkeypatch.setattr("win_dev_doctor.cli._run_fix_flow", fake_run_fix_flow)

    result = runner.invoke(app, ["fix", "--only", "git", "--dry-run"])
    assert result.exit_code == 0, result.output
    assert captured == {"dry_run": True, "yes": False, "fix_path": False, "fix_git": True}


def test_fix_only_wslconfig_delegates_to_wslconfig_flow(monkeypatch):
    captured: dict[str, object] = {}

    def fake_wslconfig(*, dry_run: bool, yes: bool, console) -> None:
        captured.update(dry_run=dry_run, yes=yes)

    monkeypatch.setattr("win_dev_doctor.cli._run_wslconfig_flow", fake_wslconfig)

    result = runner.invoke(app, ["fix", "--only", "wslconfig", "--yes"])
    assert result.exit_code == 0, result.output
    assert captured == {"dry_run": False, "yes": True}


def test_fix_only_long_paths_normalizes_underscore(monkeypatch):
    captured: dict[str, object] = {}

    def fake_long_paths(*, dry_run: bool, yes: bool, console) -> None:
        captured.update(dry_run=dry_run, yes=yes)

    monkeypatch.setattr("win_dev_doctor.cli._run_long_paths_flow", fake_long_paths)

    result = runner.invoke(app, ["fix", "--only", "long_paths", "--dry-run"])
    assert result.exit_code == 0, result.output
    assert captured == {"dry_run": True, "yes": False}


def test_fix_only_defender_delegates_to_defender_flow(monkeypatch):
    captured: dict[str, object] = {}

    def fake_defender(*, dry_run: bool, yes: bool, console) -> None:
        captured.update(dry_run=dry_run, yes=yes)

    monkeypatch.setattr("win_dev_doctor.cli._run_defender_flow", fake_defender)

    result = runner.invoke(app, ["fix", "--only", "defender", "--yes"])
    assert result.exit_code == 0, result.output
    assert captured == {"dry_run": False, "yes": True}


def test_fix_only_symlinks_prints_guide():
    result = runner.invoke(app, ["fix", "--only", "symlinks"])
    assert result.exit_code == 0, result.output
    assert "Developer Mode" in result.output


def test_fix_only_rejects_non_fixable_known_check():
    result = runner.invoke(app, ["fix", "--only", "docker"])
    assert result.exit_code != 0
    assert "does not have an automated fix" in result.output


def test_fix_only_rejects_unknown_check_with_suggestion():
    result = runner.invoke(app, ["fix", "--only", "paths"])
    assert result.exit_code != 0
    assert "Unknown check ID" in result.output
    assert "Did you mean 'path'?" in result.output


def test_fix_only_rejects_conflicting_flags():
    result = runner.invoke(app, ["fix", "--only", "path", "--no-git"])
    assert result.exit_code != 0
    plain = " ".join(_ANSI_RE.sub("", result.output).split())
    assert "Combine --only only with --dry-run or --yes" in plain
