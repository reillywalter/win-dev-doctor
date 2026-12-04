"""Tests for the GitHub CLI health check."""

from __future__ import annotations

from win_dev_doctor.checks import gh_cli
from win_dev_doctor.models import Status


def test_absent_gh_is_information(monkeypatch) -> None:
    monkeypatch.setattr(gh_cli.shutil, "which", lambda binary: None)
    result = gh_cli.GhCliCheck().run()
    assert result.status is Status.INFO
    assert "not installed" in result.summary


def test_authenticated_gh_is_ok(monkeypatch) -> None:
    monkeypatch.setattr(gh_cli.shutil, "which", lambda binary: "/opt/homebrew/bin/gh")
    monkeypatch.setattr(gh_cli, "_auth_status", lambda: (True, "Logged in to github.com"))

    result = gh_cli.GhCliCheck().run()

    assert result.status is Status.OK
    assert "authenticated" in result.summary


def test_unauthenticated_gh_warns_and_includes_output(monkeypatch) -> None:
    monkeypatch.setattr(gh_cli.shutil, "which", lambda binary: "/usr/bin/gh")
    monkeypatch.setattr(
        gh_cli,
        "_auth_status",
        lambda: (False, "You are not logged into any GitHub hosts."),
    )

    result = gh_cli.GhCliCheck().run()

    assert result.status is Status.WARN
    assert "not authenticated" in result.summary
    assert any("not logged" in line for line in result.details)
    assert "gh auth login" in (result.fix_hint or "")


def test_unreadable_auth_status_warns(monkeypatch) -> None:
    monkeypatch.setattr(gh_cli.shutil, "which", lambda binary: "/usr/bin/gh")
    monkeypatch.setattr(gh_cli, "_auth_status", lambda: None)

    result = gh_cli.GhCliCheck().run()

    assert result.status is Status.WARN
    assert "could not be read" in result.summary


def test_check_is_discovered() -> None:
    from win_dev_doctor.registry import discover_checks

    assert "gh-cli" in {check.id for check in discover_checks()}
