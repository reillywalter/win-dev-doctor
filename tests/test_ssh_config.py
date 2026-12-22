"""Tests for the ~/.ssh/config check."""

from __future__ import annotations

import os
from pathlib import Path

import pytest

from win_dev_doctor.checks import ssh_config
from win_dev_doctor.models import Status, check_tags
from win_dev_doctor.registry import discover_checks

VALID = """\
# Personal hosts
Host github.com *.example.com   # don"t trip on comments
    HostName ssh.github.com
    User=git
    Port = 443
\tIdentityFile "~/.ssh/my key"
    ProxyCommand sh -c 'echo " | nc %h %p'

Match host "build box" user ci
    SetEnv GREETING="hello world"
"""


@pytest.fixture
def config(monkeypatch, tmp_path) -> Path:
    path = tmp_path / "config"
    monkeypatch.setattr(ssh_config, "_config_path", lambda: path)
    return path


def _write(path: Path, content: str | bytes, mode: int = 0o600) -> None:
    path.write_bytes(content.encode("utf-8") if isinstance(content, str) else content)
    path.chmod(mode)


@pytest.mark.parametrize("content", ["", VALID, VALID.replace("\n", "\r\n")])
def test_valid_config_is_ok(config, content) -> None:
    _write(config, content)

    result = ssh_config.SshConfigCheck().run()

    assert result.status is Status.OK
    assert result.details == []
    assert result.fix_hint is None


def test_missing_config_is_only_information(config) -> None:
    result = ssh_config.SshConfigCheck().run()

    assert result.status is Status.INFO
    assert "optional" in result.summary


@pytest.mark.parametrize(
    ("line", "problem"),
    [
        ("HostName", "HostName has no value"),
        ("User =", "User has no value"),
        ("Port # 22", "Port has no value"),
        ('IdentityFile "~/.ssh/key', "IdentityFile has an unclosed quote"),
        ("User o'brien", "User has an unclosed quote"),
        ('ProxyCommand sh -c "nc %h %p', "ProxyCommand has an unclosed quote"),
        ("Host: github.com", "does not start with an option name"),
        ("= value", "does not start with an option name"),
        ("<<<<<<< HEAD", "does not start with an option name"),
    ],
)
def test_syntax_errors_name_the_line(config, line, problem) -> None:
    _write(config, f"Host github.com\n{line}\n")

    result = ssh_config.SshConfigCheck().run()

    assert result.status is Status.WARN
    assert "1 line(s) with syntax errors" in result.summary
    assert result.details == [f"Line 2 {problem}"]
    assert "ssh -G" in (result.fix_hint or "")


def test_details_are_limited_and_never_show_values(config) -> None:
    _write(config, 'HostName "secret.example.com\n' * 7)

    result = ssh_config.SshConfigCheck().run()

    assert "7 line(s)" in result.summary
    assert len(result.details) == 6
    assert result.details[-1] == "... and 2 more line(s)"
    assert "secret" not in str(result.to_dict())


@pytest.mark.parametrize(("encoding", "label"), [("utf-16", "UTF-16"), ("utf-8-sig", "UTF-8 with a BOM")])
def test_encodings_that_ssh_rejects_warn(config, encoding, label) -> None:
    _write(config, "Host github.com\n".encode(encoding))

    result = ssh_config.SshConfigCheck().run()

    assert result.status is Status.WARN
    assert label in result.summary
    assert "without a BOM" in (result.fix_hint or "")


def test_unreadable_config_warns(config) -> None:
    config.mkdir()

    result = ssh_config.SshConfigCheck().run()

    assert result.status is Status.WARN
    assert "cannot be read" in result.summary


@pytest.mark.skipif(os.name != "posix", reason="POSIX file modes")
@pytest.mark.parametrize(
    ("mode", "status"),
    [(0o600, Status.OK), (0o644, Status.OK), (0o664, Status.WARN), (0o602, Status.WARN)],
)
def test_posix_mode_follows_the_ssh_rule(config, mode, status) -> None:
    _write(config, VALID, mode)

    result = ssh_config.SshConfigCheck().run()

    assert result.status is status
    if status is Status.WARN:
        assert "writable by other users" in result.summary
        assert "chmod 600" in (result.fix_hint or "")


@pytest.mark.skipif(os.name != "posix", reason="POSIX file owners")
def test_posix_foreign_owner_warns(config, monkeypatch) -> None:
    _write(config, VALID)
    owner = config.stat().st_uid
    if owner == 0:
        os.chown(config, 12345, -1)
    else:
        monkeypatch.setattr(ssh_config.os, "getuid", lambda: owner + 1)

    result = ssh_config.SshConfigCheck().run()

    assert result.status is Status.WARN
    assert "owned by another user" in result.summary


def test_check_is_registered_and_tagged() -> None:
    checks = {check.id: check for check in discover_checks()}

    assert "ssh-config" in checks
    assert "security" in check_tags(checks["ssh-config"])
