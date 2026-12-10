"""Tests for the Windows PATH length limit check with a mocked registry."""

from __future__ import annotations

import sys
from types import SimpleNamespace
from typing import Any

import pytest

from win_dev_doctor.checks import path_length
from win_dev_doctor.models import Status

SYSTEM_KEY = r"SYSTEM\CurrentControlSet\Control\Session Manager\Environment"
_MISSING = object()


class FakeKey:
    """Minimal stand-in for a registry key returned by `OpenKey`."""

    def __init__(self, values: dict[str, Any]) -> None:
        self.values = values

    def __enter__(self) -> FakeKey:
        return self

    def __exit__(self, *exc: object) -> None:
        return None


class FakeWinreg(SimpleNamespace):
    """Registry double that never touches the real Windows registry."""

    HKEY_CURRENT_USER = "HKCU"
    HKEY_LOCAL_MACHINE = "HKLM"

    def __init__(self, values: dict[tuple[str, str], Any]) -> None:
        super().__init__()
        self.values = values

    def OpenKey(self, hive: str, subkey: str) -> FakeKey:
        try:
            entry = self.values[(hive, subkey)]
        except KeyError:
            raise FileNotFoundError(subkey) from None
        if isinstance(entry, OSError):
            raise entry
        return FakeKey(entry)

    def QueryValueEx(self, key: FakeKey, name: str) -> tuple[Any, int]:
        try:
            return key.values[name], 1
        except KeyError:
            raise FileNotFoundError(name) from None


def install_registry(
    monkeypatch: pytest.MonkeyPatch,
    *,
    user: Any = _MISSING,
    system: Any = _MISSING,
) -> None:
    """Point the check at a fake registry instead of the real one."""
    values: dict[tuple[str, str], Any] = {}
    if user is not _MISSING:
        values[("HKCU", "Environment")] = {"Path": user}
    if system is not _MISSING:
        values[("HKLM", SYSTEM_KEY)] = {"Path": system}
    monkeypatch.setattr(path_length.sys, "platform", "win32")
    monkeypatch.setitem(sys.modules, "winreg", FakeWinreg(values))


def test_skips_off_windows(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(path_length.sys, "platform", "linux")

    result = path_length.PathLengthCheck().run()

    assert result.status is Status.INFO
    assert result.summary == "Skipped (Windows-only)"


def test_reads_raw_registry_lengths(monkeypatch: pytest.MonkeyPatch) -> None:
    install_registry(
        monkeypatch,
        user="%USERPROFILE%\\bin",
        system="C:\\Windows\\System32",
    )

    assert path_length.read_path_lengths() == {
        "user": len("%USERPROFILE%\\bin"),
        "system": len("C:\\Windows\\System32"),
    }


@pytest.mark.parametrize(
    ("scope", "length", "expected"),
    [
        ("user", 1638, Status.OK),
        ("user", 1639, Status.WARN),
        ("user", 2048, Status.WARN),
        ("user", 2049, Status.FAIL),
        ("system", 3276, Status.OK),
        ("system", 3277, Status.WARN),
        ("system", 4096, Status.WARN),
        ("system", 4097, Status.FAIL),
    ],
)
def test_length_boundaries(
    monkeypatch: pytest.MonkeyPatch,
    scope: str,
    length: int,
    expected: Status,
) -> None:
    value = "a" * length
    if scope == "user":
        install_registry(monkeypatch, user=value)
    else:
        install_registry(monkeypatch, system=value)

    result = path_length.PathLengthCheck().run()

    assert result.status is expected
    assert str(length) in result.summary
    assert (result.fix_hint is not None) is (expected is not Status.OK)


def test_reports_both_paths_and_limits(monkeypatch: pytest.MonkeyPatch) -> None:
    install_registry(monkeypatch, user="a" * 2100, system="b" * 5000)

    result = path_length.PathLengthCheck().run()

    assert result.status is Status.FAIL
    assert "User and System PATH" in result.summary
    assert "User 2100/2048" in result.summary
    assert "System 5000/4096" in result.summary
    assert any("limit 2048" in detail for detail in result.details)
    assert any("limit 4096" in detail for detail in result.details)


def test_fix_hint_mentions_wdd_fix(monkeypatch: pytest.MonkeyPatch) -> None:
    install_registry(monkeypatch, user="a" * 2049)

    result = path_length.PathLengthCheck().run()

    assert result.fix_hint is not None
    assert "wdd fix" in result.fix_hint


def test_missing_registry_values_are_informational(monkeypatch: pytest.MonkeyPatch) -> None:
    install_registry(monkeypatch)

    result = path_length.PathLengthCheck().run()

    assert result.status is Status.INFO
    assert "unavailable" in result.summary


def test_missing_user_path_still_checks_system(monkeypatch: pytest.MonkeyPatch) -> None:
    install_registry(monkeypatch, system="a" * 4097)

    result = path_length.PathLengthCheck().run()

    assert result.status is Status.FAIL
    assert "System" in result.summary
    assert all("User" not in detail for detail in result.details)


def test_non_string_value_is_ignored(monkeypatch: pytest.MonkeyPatch) -> None:
    install_registry(monkeypatch, user=123)

    result = path_length.PathLengthCheck().run()

    assert result.status is Status.INFO


def test_permission_error_skips_scope(monkeypatch: pytest.MonkeyPatch) -> None:
    install_registry(monkeypatch, user=PermissionError("denied"), system="a" * 4097)

    result = path_length.PathLengthCheck().run()

    assert result.status is Status.FAIL
    assert "System" in result.summary
