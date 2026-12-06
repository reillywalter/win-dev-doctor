"""Tests for the Zig compiler toolchain check."""

from __future__ import annotations

import subprocess

from win_dev_doctor.checks import zig
from win_dev_doctor.models import Status
from win_dev_doctor.registry import discover_checks


def test_absent_zig_is_info(monkeypatch) -> None:
    monkeypatch.setattr(zig.shutil, "which", lambda _binary: None)

    result = zig.ZigCheck().run()

    assert result.status is Status.INFO
    assert "not installed" in result.summary
    assert "ziglang.org" in (result.fix_hint or "")


def test_installed_zig_is_ok(monkeypatch) -> None:
    monkeypatch.setattr(
        zig.shutil,
        "which",
        lambda binary: "/fake/zig" if binary == "zig" else None,
    )

    def fake_run(cmd, **kwargs):
        assert cmd == ["/fake/zig", "version"]
        return subprocess.CompletedProcess(cmd, 0, stdout="0.13.0\n", stderr="")

    monkeypatch.setattr(zig.subprocess, "run", fake_run)

    result = zig.ZigCheck().run()

    assert result.status is Status.OK
    assert result.summary == "Zig 0.13.0"
    assert "version: 0.13.0" in result.details
    assert "zig: /fake/zig" in result.details


def test_unreadable_version_nonzero_warns(monkeypatch) -> None:
    monkeypatch.setattr(zig.shutil, "which", lambda _binary: "/fake/zig")
    monkeypatch.setattr(
        zig.subprocess,
        "run",
        lambda cmd, **kwargs: subprocess.CompletedProcess(cmd, 1, stdout="", stderr="error"),
    )

    result = zig.ZigCheck().run()

    assert result.status is Status.WARN
    assert "could not be read" in result.summary


def test_unreadable_version_timeout_warns(monkeypatch) -> None:
    monkeypatch.setattr(zig.shutil, "which", lambda _binary: "/fake/zig")

    def fake_run(cmd, **kwargs):
        raise subprocess.TimeoutExpired(cmd, 5)

    monkeypatch.setattr(zig.subprocess, "run", fake_run)

    result = zig.ZigCheck().run()

    assert result.status is Status.WARN
    assert "could not be read" in result.summary


def test_check_is_discovered() -> None:
    assert "zig" in {check.id for check in discover_checks()}
