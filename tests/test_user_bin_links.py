"""Tests for the user dev bin broken symlinks and zero-byte shims check."""

from __future__ import annotations

from pathlib import Path

from win_dev_doctor.checks import user_bin_links
from win_dev_doctor.models import Status


def test_no_bin_dirs_returns_info(monkeypatch, tmp_path: Path) -> None:
    monkeypatch.setattr(user_bin_links.Path, "home", classmethod(lambda cls: tmp_path))
    monkeypatch.delenv("CARGO_HOME", raising=False)
    monkeypatch.delenv("APPDATA", raising=False)
    monkeypatch.delenv("GOBIN", raising=False)

    result = user_bin_links.UserBinLinksCheck().run()

    assert result.status is Status.INFO
    assert "No user dev bin directories" in result.summary


def test_healthy_bin_dirs_return_ok(monkeypatch, tmp_path: Path) -> None:
    local_bin = tmp_path / ".local" / "bin"
    local_bin.mkdir(parents=True)
    (local_bin / "tool.exe").write_bytes(b"MZbinary")
    (local_bin / ".keep").write_bytes(b"")  # dotfile ignored

    monkeypatch.setattr(user_bin_links.Path, "home", classmethod(lambda cls: tmp_path))
    monkeypatch.delenv("CARGO_HOME", raising=False)
    monkeypatch.delenv("APPDATA", raising=False)
    monkeypatch.delenv("GOBIN", raising=False)

    result = user_bin_links.UserBinLinksCheck().run()

    assert result.status is Status.OK
    assert "No broken symlinks or zero-byte shims" in result.summary
    assert len(result.details) == 1


def test_zero_byte_shim_warns(monkeypatch, tmp_path: Path) -> None:
    npm_dir = tmp_path / "npm"
    npm_dir.mkdir()
    (npm_dir / "dead-cli.cmd").write_bytes(b"")

    monkeypatch.setattr(user_bin_links.Path, "home", classmethod(lambda cls: tmp_path))
    monkeypatch.delenv("CARGO_HOME", raising=False)
    monkeypatch.setenv("APPDATA", str(tmp_path))
    monkeypatch.delenv("GOBIN", raising=False)

    result = user_bin_links.UserBinLinksCheck().run()

    assert result.status is Status.WARN
    assert "1 zero-byte shim(s)" in result.summary
    assert any("dead-cli.cmd" in line for line in result.details)
    assert result.fix_hint


def test_broken_symlink_warns(monkeypatch, tmp_path: Path) -> None:
    cargo_bin = tmp_path / "cargo" / "bin"
    cargo_bin.mkdir(parents=True)
    dead_link = cargo_bin / "ghost-tool"
    try:
        dead_link.symlink_to(tmp_path / "missing-target")
    except OSError:
        return

    monkeypatch.setattr(user_bin_links.Path, "home", classmethod(lambda cls: tmp_path))
    monkeypatch.setenv("CARGO_HOME", str(tmp_path / "cargo"))
    monkeypatch.delenv("APPDATA", raising=False)
    monkeypatch.delenv("GOBIN", raising=False)

    result = user_bin_links.UserBinLinksCheck().run()

    assert result.status is Status.WARN
    assert "1 broken symlink(s)" in result.summary
    assert any("ghost-tool" in line for line in result.details)


def test_valid_symlink_is_not_flagged(monkeypatch, tmp_path: Path) -> None:
    go_bin = tmp_path / "go" / "bin"
    go_bin.mkdir(parents=True)
    real_tool = tmp_path / "real-tool"
    real_tool.write_bytes(b"ELF")
    link = go_bin / "mytool"
    try:
        link.symlink_to(real_tool)
    except OSError:
        return

    monkeypatch.setattr(user_bin_links.Path, "home", classmethod(lambda cls: tmp_path))
    monkeypatch.delenv("CARGO_HOME", raising=False)
    monkeypatch.delenv("APPDATA", raising=False)
    monkeypatch.delenv("GOBIN", raising=False)

    result = user_bin_links.UserBinLinksCheck().run()

    assert result.status is Status.OK


def test_user_bin_links_check_is_discovered() -> None:
    from win_dev_doctor.registry import discover_checks

    checks = {check.id: check for check in discover_checks()}
    assert "user-bin-links" in checks
