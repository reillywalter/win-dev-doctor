"""Mocked tests for the `.wslconfig` WSL2 memory/swap limit check."""

from __future__ import annotations

from pathlib import Path

import pytest

from win_dev_doctor import fixer
from win_dev_doctor.checks import wslconfig
from win_dev_doctor.models import Status
from win_dev_doctor.registry import discover_checks

GIB = 1024**3


@pytest.fixture
def wsl_home(monkeypatch, tmp_path: Path) -> Path:
    """Pretend to run on Windows with USERPROFILE in tmp_path, 32 GB of RAM and one WSL distro."""
    home = tmp_path / "home"
    home.mkdir()
    monkeypatch.setattr(wslconfig.sys, "platform", "win32")
    monkeypatch.setenv("USERPROFILE", str(home))
    monkeypatch.setattr(fixer, "_total_memory_bytes", lambda: 32 * GIB)
    monkeypatch.setattr(wslconfig, "list_wsl_distros", lambda: ["Ubuntu", "docker-desktop"])
    return home


def test_skips_off_windows(monkeypatch) -> None:
    monkeypatch.setattr(wslconfig.sys, "platform", "linux")
    monkeypatch.setattr(wslconfig, "list_wsl_distros", lambda: pytest.fail("unexpected WSL probe"))
    result = wslconfig.WslConfigCheck().run()
    assert result.status is Status.INFO
    assert result.summary == "Skipped (Windows-only)"


def test_missing_file_with_wsl_distros_warns(wsl_home: Path) -> None:
    result = wslconfig.WslConfigCheck().run()
    assert result.status is Status.WARN
    assert "memory" in result.summary and "swap" in result.summary
    assert "wdd fix --wslconfig" in (result.fix_hint or "")
    assert "memory=8GB" in (result.fix_hint or "")
    assert not (wsl_home / ".wslconfig").exists()


def test_file_without_memory_cap_warns(wsl_home: Path) -> None:
    target = wsl_home / ".wslconfig"
    original = "[wsl2]\nswap=2GB\n"
    target.write_text(original, encoding="utf-8")
    result = wslconfig.WslConfigCheck().run()
    assert result.status is Status.WARN
    assert "memory" in result.summary and "swap" not in result.summary
    assert "wdd fix --wslconfig" in (result.fix_hint or "")
    assert target.read_text(encoding="utf-8") == original


def test_memory_and_swap_capped_is_ok(monkeypatch, wsl_home: Path) -> None:
    (wsl_home / ".wslconfig").write_text("[wsl2]\nmemory=6GB\nswap=0\n", encoding="utf-8")
    monkeypatch.setattr(wslconfig, "list_wsl_distros", lambda: pytest.fail("unexpected WSL probe"))
    result = wslconfig.WslConfigCheck().run()
    assert result.status is Status.OK
    assert "6GB" in result.summary and "swap 0" in result.summary


def test_memory_capped_without_swap_is_ok_and_mentions_swap(wsl_home: Path) -> None:
    (wsl_home / ".wslconfig").write_text("[wsl2]\r\nmemory=4GB\r\n", encoding="utf-8")
    result = wslconfig.WslConfigCheck().run()
    assert result.status is Status.OK
    assert "4GB" in result.summary and "swap" in result.summary
    assert "wdd fix --wslconfig" in (result.fix_hint or "")


@pytest.mark.parametrize("distros", [None, []])
def test_no_wsl_distros_skips_without_warning(monkeypatch, wsl_home: Path, distros) -> None:
    monkeypatch.setattr(wslconfig, "list_wsl_distros", lambda: distros)
    result = wslconfig.WslConfigCheck().run()
    assert result.status is Status.INFO
    assert "skipped" in result.summary


def test_unreadable_file_warns(wsl_home: Path) -> None:
    (wsl_home / ".wslconfig").write_bytes(b"[wsl2]\nmemory=\xff\n")
    result = wslconfig.WslConfigCheck().run()
    assert result.status is Status.WARN
    assert "UTF-8" in result.summary


def test_is_discovered() -> None:
    assert [check.id for check in discover_checks(["wslconfig"])] == ["wslconfig"]


@pytest.mark.parametrize(
    ("memory", "swap", "expected"),
    [
        ("33GB", "0", "memory"),
        ("8GB", "32769mb", "swap"),
        ("64GB # custom", "40GB", "memory and swap"),
    ],
)
def test_limits_above_host_ram_warn_without_editing(wsl_home: Path, memory, swap, expected) -> None:
    path = wsl_home / ".wslconfig"
    original = f"[wsl2]\nmemory={memory}\nswap={swap}\n"
    path.write_text(original, encoding="utf-8")
    result = wslconfig.WslConfigCheck().run()
    assert result.status is Status.WARN
    assert f"{expected} above physical RAM" in result.summary
    assert "wdd fix" not in (result.fix_hint or "")
    assert path.read_text(encoding="utf-8") == original


def test_limits_equal_to_host_ram_are_not_oversized(wsl_home: Path) -> None:
    (wsl_home / ".wslconfig").write_text("[wsl2]\nmemory=32GB\nswap=32768MB\n", encoding="utf-8")
    assert wslconfig.WslConfigCheck().run().status is Status.OK
