"""Tests for the Codex CLI check."""

import subprocess

import pytest

from win_dev_doctor.checks import codex
from win_dev_doctor.models import Status


@pytest.fixture
def config(tmp_path, monkeypatch):
    monkeypatch.delenv("CODEX_HOME", raising=False)
    monkeypatch.setattr(codex.Path, "home", lambda: tmp_path)
    monkeypatch.setattr(codex, "which_tool", lambda name: "codex.exe")

    def run(args, **kwargs):
        assert args == ["codex.exe", "--version"]
        assert kwargs["timeout"] and kwargs["check"]
        return subprocess.CompletedProcess(args, 0, "codex-cli 1.0\n", "")

    monkeypatch.setattr(codex.subprocess, "run", run)
    directory = tmp_path / ".codex"
    directory.mkdir()
    return directory / "config.toml"


def test_codex_absent(monkeypatch):
    monkeypatch.setattr(codex, "which_tool", lambda name: None)
    assert codex.CodexCheck().run().status == Status.INFO


def test_codex_default_and_valid_config(config):
    check = codex.CodexCheck()
    assert check.run().status == Status.OK
    config.write_text('[profiles.dev]\nmodel = "example"', encoding="utf-8")
    result = check.run()
    assert result.status == Status.OK
    assert result.summary == "codex-cli 1.0"
    assert "Valid TOML" in result.details[0]


@pytest.mark.parametrize("bad", [b"key = private_value", b"\xff"])
def test_codex_home_overrides_default_without_echoing_config(config, monkeypatch, bad):
    other = config.parent / "alternative"
    other.mkdir()
    monkeypatch.setenv("CODEX_HOME", str(other))
    (other / "config.toml").write_bytes(bad)
    result = codex.CodexCheck().run()
    assert result.status == Status.WARN
    assert "private_value" not in str(result.to_dict())
    assert "TOML" in result.fix_hint


def test_config_is_directory(config):
    config.mkdir()
    assert codex.CodexCheck().run().status == Status.WARN


def test_version_timeout(config, monkeypatch):
    def timeout(*args, **kwargs):
        raise subprocess.TimeoutExpired("codex", 5)

    monkeypatch.setattr(codex.subprocess, "run", timeout)
    result = codex.CodexCheck().run()
    assert result.status == Status.WARN
    assert "--version" in result.fix_hint
