"""Tests for the Go toolchain check."""

from __future__ import annotations

import os
from pathlib import Path

from win_dev_doctor.checks import golang
from win_dev_doctor.models import Status


def _go_env(gopath: Path) -> dict[str, str]:
    return {
        "GOPATH": str(gopath),
        "GOMODCACHE": str(gopath / "pkg" / "mod"),
        "GOROOT": "/usr/local/go",
    }


def test_absent_go_is_information(monkeypatch) -> None:
    monkeypatch.setattr(golang.shutil, "which", lambda binary: None)
    result = golang.GolangCheck().run()
    assert result.status is Status.INFO
    assert "not" in result.summary


def test_go_with_gopath_bin_on_path_is_ok(tmp_path: Path, monkeypatch) -> None:
    gopath = tmp_path / "go"
    monkeypatch.setattr(golang.shutil, "which", lambda binary: "/usr/local/bin/go")
    monkeypatch.setattr(golang, "_go_version", lambda: "go version go1.24.0 darwin/arm64")
    monkeypatch.setattr(golang, "_go_env", lambda: _go_env(gopath))
    monkeypatch.setenv("PATH", str(gopath / "bin"))

    result = golang.GolangCheck().run()

    assert result.status is Status.OK
    assert "go1.24.0" in result.summary
    assert "GOPATH=" + str(gopath) in result.details
    assert "GOMODCACHE=" + str(gopath / "pkg" / "mod") in result.details
    assert "GOROOT=/usr/local/go" in result.details


def test_missing_gopath_bin_warns_with_exact_folder(tmp_path: Path, monkeypatch) -> None:
    gopath = tmp_path / "go"
    monkeypatch.setattr(golang.shutil, "which", lambda binary: "/usr/local/bin/go")
    monkeypatch.setattr(golang, "_go_version", lambda: "go version go1.24.0")
    monkeypatch.setattr(golang, "_go_env", lambda: _go_env(gopath))
    monkeypatch.setenv("PATH", str(tmp_path / "bin"))

    result = golang.GolangCheck().run()

    expected = str(gopath / "bin")
    assert result.status is Status.WARN
    assert expected in result.summary or any(expected in item for item in result.details)
    assert any(expected in item for item in result.details)
    assert expected in (result.fix_hint or "")


def test_unreadable_go_env_warns(monkeypatch) -> None:
    monkeypatch.setattr(golang.shutil, "which", lambda binary: "/usr/local/bin/go")
    monkeypatch.setattr(golang, "_go_version", lambda: "go version go1.24.0")
    monkeypatch.setattr(golang, "_go_env", lambda: None)

    result = golang.GolangCheck().run()

    assert result.status is Status.WARN
    assert "could not be read" in result.summary


def test_multiple_gopath_entries_are_checked_independently(tmp_path: Path) -> None:
    first = tmp_path / "first"
    second = tmp_path / "second"
    path = str(first / "bin")

    missing = golang.missing_gopath_bins(f"{first}{os.pathsep}{second}", path)

    assert missing == [str(second / "bin")]


def test_check_is_discovered() -> None:
    from win_dev_doctor.registry import discover_checks

    assert "golang" in {check.id for check in discover_checks()}
