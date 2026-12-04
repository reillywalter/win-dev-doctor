"""Tests for the Git LFS health check."""

from __future__ import annotations

from win_dev_doctor.checks import git_lfs
from win_dev_doctor.models import Status

LFS_ENV = """git-lfs/3.6.0 (GitHub; windows amd64; go 1.23.2)
git config filter.lfs.process = "git-lfs filter-process"
git config filter.lfs.smudge = "git-lfs smudge -- %f"
git config filter.lfs.clean = "git-lfs clean -- %f"
"""


def _installed(monkeypatch) -> None:
    monkeypatch.setattr(git_lfs.shutil, "which", lambda binary: f"/usr/bin/{binary}")


def test_missing_git_lfs_is_information(monkeypatch) -> None:
    monkeypatch.setattr(git_lfs.shutil, "which", lambda binary: None)
    result = git_lfs.GitLfsCheck().run()
    assert result.status is Status.INFO
    assert "not installed" in result.summary


def test_initialized_filter_is_ok(monkeypatch) -> None:
    _installed(monkeypatch)
    monkeypatch.setattr(git_lfs, "_git_lfs_env", lambda: LFS_ENV)

    result = git_lfs.GitLfsCheck().run()

    assert result.status is Status.OK
    assert "initialized" in result.summary


def test_missing_smudge_filter_warns(monkeypatch) -> None:
    _installed(monkeypatch)
    monkeypatch.setattr(git_lfs, "_git_lfs_env", lambda: "git-lfs/3.6.0\n")

    result = git_lfs.GitLfsCheck().run()

    assert result.status is Status.WARN
    assert "filter.lfs.smudge" in (result.details[0] if result.details else "")
    assert "git lfs install" in (result.fix_hint or "")


def test_unreadable_lfs_environment_warns(monkeypatch) -> None:
    _installed(monkeypatch)
    monkeypatch.setattr(git_lfs, "_git_lfs_env", lambda: None)

    result = git_lfs.GitLfsCheck().run()

    assert result.status is Status.WARN
    assert "could not be read" in result.summary


def test_filter_detection_does_not_match_an_empty_value() -> None:
    assert not git_lfs.filters_initialized('git config filter.lfs.smudge = ""')
    assert git_lfs.filters_initialized('git config filter.lfs.smudge = "git-lfs smudge -- %f"')


def test_check_is_discovered() -> None:
    from win_dev_doctor.registry import discover_checks

    assert "git-lfs" in {check.id for check in discover_checks()}
