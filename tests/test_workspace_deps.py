"""Tests for the workspace dependency/build bloat check."""

from __future__ import annotations

from pathlib import Path

from win_dev_doctor.checks import workspace_deps
from win_dev_doctor.models import Status, is_slow_check


def test_no_dep_dirs_returns_info(monkeypatch, tmp_path: Path) -> None:
    (tmp_path / "src").mkdir()
    (tmp_path / "src" / "main.py").write_text("print('hi')\n", encoding="utf-8")
    monkeypatch.chdir(tmp_path)

    result = workspace_deps.WorkspaceDepsCheck().run()

    assert result.status is Status.INFO
    assert "No dependency" in result.summary


def test_small_dep_dirs_return_ok_sorted_by_size(monkeypatch, tmp_path: Path) -> None:
    nm = tmp_path / "node_modules"
    nm.mkdir()
    (nm / "pkg.js").write_bytes(b"a" * 4096)

    venv = tmp_path / ".venv"
    venv.mkdir()
    (venv / "py.bin").write_bytes(b"b" * 1024)

    monkeypatch.chdir(tmp_path)

    result = workspace_deps.WorkspaceDepsCheck().run()

    assert result.status is Status.OK
    assert "2 workspace" in result.summary
    assert result.details[0].startswith("node_modules:")
    assert result.details[1].startswith(".venv:")


def test_bloated_dep_dir_warns(monkeypatch, tmp_path: Path) -> None:
    target = tmp_path / "target"
    target.mkdir()
    (target / "debug.bin").write_bytes(b"x" * 2048)

    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(workspace_deps, "WARN_SINGLE_BYTES", 1024)

    result = workspace_deps.WorkspaceDepsCheck().run()

    assert result.status is Status.WARN
    assert result.fix_hint
    assert any(line.startswith("target:") for line in result.details)


def test_total_threshold_warns(monkeypatch, tmp_path: Path) -> None:
    for name in ("node_modules", ".venv"):
        d = tmp_path / name
        d.mkdir()
        (d / "data.bin").write_bytes(b"z" * 1024)

    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(workspace_deps, "WARN_SINGLE_BYTES", 10 * 1024)
    monkeypatch.setattr(workspace_deps, "WARN_TOTAL_BYTES", 1500)

    result = workspace_deps.WorkspaceDepsCheck().run()

    assert result.status is Status.WARN
    assert "2 workspace" in result.summary


def test_nested_dep_dir_is_not_double_counted(monkeypatch, tmp_path: Path) -> None:
    outer = tmp_path / "node_modules"
    inner = outer / "foo" / "node_modules"
    inner.mkdir(parents=True)
    (inner / "file.js").write_bytes(b"x" * 1000)

    found = workspace_deps.find_workspace_dep_dirs(tmp_path)

    assert len(found) == 1
    assert found[0][0] == outer
    assert found[0][1] == 1000


def test_symlink_dep_dir_is_skipped(tmp_path: Path) -> None:
    real_dir = tmp_path / "real_storage"
    real_dir.mkdir()
    (real_dir / "big.bin").write_bytes(b"x" * 2048)
    link = tmp_path / "node_modules"
    try:
        link.symlink_to(real_dir, target_is_directory=True)
    except OSError:
        return

    found = workspace_deps.find_workspace_dep_dirs(tmp_path)
    assert found == []


def test_workspace_deps_check_is_discovered_and_marked_slow() -> None:
    from win_dev_doctor.registry import discover_checks

    checks = {check.id: check for check in discover_checks()}
    assert "workspace-deps" in checks
    assert is_slow_check(checks["workspace-deps"])
