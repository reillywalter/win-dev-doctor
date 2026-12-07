"""Tests for the global Git ignore check."""

from __future__ import annotations

from win_dev_doctor.checks import gitignore_global
from win_dev_doctor.models import Status


def test_git_missing_is_information(monkeypatch) -> None:
    monkeypatch.setattr(gitignore_global.shutil, "which", lambda binary: None)

    result = gitignore_global.GitignoreGlobalCheck().run()

    assert result.status is Status.INFO
    assert result.summary == "git is not in PATH (skipped)"


def test_unconfigured_global_ignore_file_is_optional(monkeypatch) -> None:
    monkeypatch.setattr(gitignore_global.shutil, "which", lambda binary: "git")
    monkeypatch.setattr(gitignore_global, "_git_config_get", lambda key: None)

    result = gitignore_global.GitignoreGlobalCheck().run()

    assert result.status is Status.INFO
    assert "optional" in result.summary


def test_existing_global_ignore_file_is_ok(tmp_path, monkeypatch) -> None:
    ignore_file = tmp_path / "global-ignore"
    ignore_file.write_text("*.local\n", encoding="utf-8")
    monkeypatch.setattr(gitignore_global.shutil, "which", lambda binary: "git")
    monkeypatch.setattr(gitignore_global, "_git_config_get", lambda key: str(ignore_file))

    result = gitignore_global.GitignoreGlobalCheck().run()

    assert result.status is Status.OK
    assert str(ignore_file) in result.summary


def test_missing_configured_file_warns(tmp_path, monkeypatch) -> None:
    ignore_file = tmp_path / "missing-ignore"
    monkeypatch.setattr(gitignore_global.shutil, "which", lambda binary: "git")
    monkeypatch.setattr(gitignore_global, "_git_config_get", lambda key: str(ignore_file))

    result = gitignore_global.GitignoreGlobalCheck().run()

    assert result.status is Status.WARN
    assert str(ignore_file) in result.summary
    assert result.fix_hint is not None


def test_tilde_in_configured_path_expands_to_home(tmp_path, monkeypatch) -> None:
    home = tmp_path / "home"
    config_dir = home / ".config" / "git"
    config_dir.mkdir(parents=True)
    ignore_file = config_dir / "ignore"
    ignore_file.touch()
    monkeypatch.setattr(gitignore_global.shutil, "which", lambda binary: "git")
    monkeypatch.setenv("HOME", str(home))
    monkeypatch.setenv("USERPROFILE", str(home))
    monkeypatch.setattr(gitignore_global, "_git_config_get", lambda key: "~/.config/git/ignore")

    result = gitignore_global.GitignoreGlobalCheck().run()

    assert result.status is Status.OK
    assert str(ignore_file) in result.summary


def test_check_is_discovered() -> None:
    from win_dev_doctor.registry import discover_checks

    assert "gitignore-global" in {check.id for check in discover_checks()}
