"""Tests for Linux inotify and open-file limit diagnostics."""

from __future__ import annotations

from pathlib import Path

from win_dev_doctor.checks import linux_limits
from win_dev_doctor.models import Status


def test_non_linux_returns_info(monkeypatch) -> None:
    monkeypatch.setattr(linux_limits.sys, "platform", "darwin")
    result = linux_limits.LinuxLimitsCheck().run()
    assert result.status is Status.INFO
    assert result.summary == "Skipped (Linux/WSL only)"


def test_low_limits_warn(monkeypatch) -> None:
    monkeypatch.setattr(linux_limits.sys, "platform", "linux")
    monkeypatch.setattr(linux_limits, "read_max_user_watches", lambda: 8_192)
    monkeypatch.setattr(linux_limits, "read_nofile_limit", lambda: (1_024, 4_096))

    result = linux_limits.LinuxLimitsCheck().run()

    assert result.status is Status.WARN
    assert any("max_user_watches" in item for item in result.details)
    assert any("Open-file soft limit" in item for item in result.details)
    assert "sysctl" in (result.fix_hint or "")
    assert "ulimit -n 4,096" in (result.fix_hint or "")


def test_sufficient_limits_are_ok(monkeypatch) -> None:
    monkeypatch.setattr(linux_limits.sys, "platform", "linux")
    monkeypatch.setattr(linux_limits, "read_max_user_watches", lambda: 524_288)
    monkeypatch.setattr(linux_limits, "read_nofile_limit", lambda: (65_536, 65_536))

    result = linux_limits.LinuxLimitsCheck().run()

    assert result.status is Status.OK
    assert any("max_user_watches=524288" in item for item in result.details)
    assert any("soft=65536" in item for item in result.details)


def test_read_watches_accepts_proc_format(tmp_path: Path) -> None:
    proc_file = tmp_path / "max_user_watches"
    proc_file.write_text("65536\n", encoding="utf-8")
    assert linux_limits.read_max_user_watches(proc_file) == 65_536


def test_read_watches_handles_missing_or_invalid_content(tmp_path: Path) -> None:
    assert linux_limits.read_max_user_watches(tmp_path / "missing") is None
    invalid = tmp_path / "invalid"
    invalid.write_text("not-a-number", encoding="utf-8")
    assert linux_limits.read_max_user_watches(invalid) is None


def test_check_is_discovered() -> None:
    from win_dev_doctor.registry import discover_checks

    assert "linux-limits" in {check.id for check in discover_checks()}
