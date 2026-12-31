"""Tests for Windows Terminal settings health check."""

from __future__ import annotations

import json

import pytest

from win_dev_doctor.checks import windows_terminal
from win_dev_doctor.models import Status


def _set_windows(monkeypatch) -> None:
    monkeypatch.setattr(windows_terminal.sys, "platform", "win32")


def _settings_path(tmp_path):
    return tmp_path.joinpath(*windows_terminal.SETTINGS_RELATIVE_PATH)


@pytest.mark.parametrize(
    ("selector", "override", "expected"),
    [
        ("{ABC}", {"font": {"face": "JetBrainsMono Nerd Font"}}, "Nerd Font"),
        ("Shell", {"fontFace": "Cascadia Code NF"}, "Nerd Font"),
        ("Shell", {"font": {"size": 12}}, "Consolas"),
        ("Shell", {"font": {"face": "Custom Face"}}, "coverage unknown"),
        ("Unavailable", {}, "Consolas"),
    ],
)
def test_default_profile_font(monkeypatch, tmp_path, selector, override, expected):
    _set_windows(monkeypatch)
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path))
    path = _settings_path(tmp_path)
    path.parent.mkdir(parents=True)
    settings = {
        "defaultProfile": selector,
        "profiles": {
            "defaults": {"font": {"face": "Consolas"}},
            "list": [
                {"name": "Other", "font": {"face": "Unrelated"}},
                {"name": "Shell", "guid": "{abc}", "commandline": "private-command", **override},
            ],
        },
    }
    path.write_text(json.dumps(settings), encoding="utf-8")

    result = windows_terminal.WindowsTerminalCheck().run()

    assert result.status is Status.OK
    assert expected in " ".join(result.details)
    assert "private-command" not in str(result.to_dict())
    assert "Unrelated" not in str(result.details)


@pytest.mark.parametrize("profiles", [None, {}, {"list": [None], "defaults": {"font": 42}}])
def test_no_explicit_font(monkeypatch, tmp_path, profiles):
    _set_windows(monkeypatch)
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path))
    path = _settings_path(tmp_path)
    path.parent.mkdir(parents=True)
    path.write_text(json.dumps({"profiles": profiles}), encoding="utf-8")

    result = windows_terminal.WindowsTerminalCheck().run()

    assert result.status is Status.OK
    assert "No explicit font" in " ".join(result.details)


def test_windows_terminal_skips_non_windows(monkeypatch) -> None:
    monkeypatch.setattr(windows_terminal.sys, "platform", "linux")

    result = windows_terminal.WindowsTerminalCheck().run()

    assert result.status is Status.INFO
    assert "skipped on non-Windows" in result.summary


def test_windows_terminal_not_installed(monkeypatch, tmp_path) -> None:
    _set_windows(monkeypatch)
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path))

    result = windows_terminal.WindowsTerminalCheck().run()

    assert result.status is Status.INFO
    assert result.summary == "Windows Terminal not installed."


def test_windows_terminal_invalid_json_fails(monkeypatch, tmp_path) -> None:
    _set_windows(monkeypatch)
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path))
    settings_path = _settings_path(tmp_path)
    settings_path.parent.mkdir(parents=True)
    settings_path.write_text("{ invalid json", encoding="utf-8")

    result = windows_terminal.WindowsTerminalCheck().run()

    assert result.status is Status.FAIL
    assert str(settings_path) in result.summary
    assert "parse" in result.summary.lower() or "line" in result.summary.lower()


def test_windows_terminal_valid_json_passes(monkeypatch, tmp_path) -> None:
    _set_windows(monkeypatch)
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path))
    settings_path = _settings_path(tmp_path)
    settings_path.parent.mkdir(parents=True)
    settings_path.write_text(json.dumps({"profiles": {"defaults": {}}}), encoding="utf-8")

    result = windows_terminal.WindowsTerminalCheck().run()

    assert result.status is Status.OK
    assert str(settings_path) in result.summary
