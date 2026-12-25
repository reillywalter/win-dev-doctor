"""Claude Code checks use a simulated CLI and isolated user settings."""

import subprocess

import pytest

from win_dev_doctor.checks import claude
from win_dev_doctor.models import Status


@pytest.fixture
def cli(tmp_path, monkeypatch):
    monkeypatch.setenv("CLAUDE_CONFIG_DIR", str(tmp_path))
    monkeypatch.setattr(claude.shutil, "which", lambda name: "claude.exe")

    def version(args, **kwargs):
        assert args == ["claude.exe", "--version"]
        assert kwargs["timeout"] == 5 and kwargs["check"]
        return subprocess.CompletedProcess(args, 0, "2.1.0 (Claude Code)\n", "")

    monkeypatch.setattr(claude.subprocess, "run", version)
    return tmp_path / "settings.json"


def test_missing_cli(monkeypatch):
    monkeypatch.setattr(claude.shutil, "which", lambda name: None)
    assert claude.ClaudeCheck().run().status == Status.INFO


def test_optional_settings(cli):
    result = claude.ClaudeCheck().run()
    assert result.status == Status.OK
    assert "2.1.0" in result.summary
    assert "No optional" in result.details[0]


def test_default_location(cli, tmp_path, monkeypatch):
    monkeypatch.delenv("CLAUDE_CONFIG_DIR")
    monkeypatch.setattr(claude.Path, "home", lambda: tmp_path)
    directory = tmp_path / ".claude"
    directory.mkdir()
    (directory / "settings.json").write_text('{"env": {}}', encoding="utf-8-sig")
    result = claude.ClaudeCheck().run()
    assert result.status == Status.OK
    assert "valid JSON" in result.details[0]


@pytest.mark.parametrize("content", [b'{"private": secret}', b"[]", b"\xff"])
def test_bad_settings(cli, content):
    cli.write_bytes(content)
    result = claude.ClaudeCheck().run()
    assert result.status == Status.WARN
    assert "settings.json" in result.details[0]
    assert "secret" not in str(result.to_dict())


def test_timeout_and_bad_json(cli, monkeypatch):
    def timeout(*args, **kwargs):
        raise subprocess.TimeoutExpired("claude", 5)

    monkeypatch.setattr(claude.subprocess, "run", timeout)
    cli.write_text("{", encoding="utf-8")
    result = claude.ClaudeCheck().run()
    assert result.status == Status.WARN
    assert len(result.details) == 2
    assert "line 1" in result.details[1]
