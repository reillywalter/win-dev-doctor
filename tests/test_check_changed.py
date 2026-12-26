"""Tests for `wdd check --changed` and `wdd check --failed` snapshot tracking."""

from __future__ import annotations

import json
import re

from typer.testing import CliRunner

from win_dev_doctor.check_history import load_check_snapshot, save_check_snapshot
from win_dev_doctor.cli import app
from win_dev_doctor.models import BaseCheck, CheckResult, Status

runner = CliRunner()
_ANSI_RE = re.compile(r"\x1b\[[0-9;]*m")


class _StubCheck(BaseCheck):
    def __init__(self, check_id: str, status: Status) -> None:
        self.id = check_id
        self.name = check_id.upper()
        self.category = "environment"
        self._status = status

    def run(self) -> CheckResult:
        return CheckResult(
            check_id=self.id,
            name=self.name,
            category=self.category,
            status=self._status,
            summary=f"{self.id} {self._status.value}",
        )


def test_save_and_load_snapshot_tracks_changes(tmp_path):
    snap_path = tmp_path / "last-check.json"
    first = [
        CheckResult("alpha", "Alpha", "environment", Status.OK, "ok"),
        CheckResult("beta", "Beta", "environment", Status.WARN, "warn"),
    ]
    save_check_snapshot(first, path=snap_path)
    loaded = load_check_snapshot(snap_path)
    assert loaded is not None
    assert loaded.statuses == {"alpha": "ok", "beta": "warn"}
    assert loaded.failing_ids == {"beta"}
    # No prior run to diff against -> falls back to failing/warning IDs.
    assert loaded.changed_ids == {"beta"}

    # Second run: alpha regresses to FAIL, beta stays WARN -> only alpha changed.
    second = [
        CheckResult("alpha", "Alpha", "environment", Status.FAIL, "fail"),
        CheckResult("beta", "Beta", "environment", Status.WARN, "warn"),
    ]
    save_check_snapshot(second, path=snap_path)
    loaded2 = load_check_snapshot(snap_path)
    assert loaded2 is not None
    assert loaded2.changed == ("alpha",)
    assert loaded2.changed_ids == {"alpha"}
    assert loaded2.failing_ids == {"alpha", "beta"}


def test_check_failed_reruns_only_previously_failing_or_warning(monkeypatch, tmp_path):
    snap_path = tmp_path / "snap.json"
    monkeypatch.setenv("WDD_SNAPSHOT_PATH", str(snap_path))
    monkeypatch.setattr(
        "win_dev_doctor.cli.discover_checks",
        lambda selected=None, include_deep=False: [
            _StubCheck("ok-one", Status.OK),
            _StubCheck("warn-one", Status.WARN),
            _StubCheck("fail-one", Status.FAIL),
        ],
    )
    first = runner.invoke(app, ["check", "--json"])
    assert first.exit_code == 0, first.output

    # Now re-run with --failed: only warn-one and fail-one should run.
    second = runner.invoke(app, ["check", "--failed", "--json"])
    assert second.exit_code == 0, second.output
    data = json.loads(second.output)
    assert [row["id"] for row in data] == ["warn-one", "fail-one"]


def test_check_changed_reruns_checks_whose_status_changed(monkeypatch, tmp_path):
    snap_path = tmp_path / "snap.json"
    monkeypatch.setenv("WDD_SNAPSHOT_PATH", str(snap_path))
    state = {"alpha": Status.OK, "beta": Status.OK}

    def fake_discover(selected=None, include_deep=False):
        return [_StubCheck("alpha", state["alpha"]), _StubCheck("beta", state["beta"])]

    monkeypatch.setattr("win_dev_doctor.cli.discover_checks", fake_discover)
    assert runner.invoke(app, ["check", "--json"]).exit_code == 0

    state["beta"] = Status.WARN
    assert runner.invoke(app, ["check", "--json"]).exit_code == 0

    res = runner.invoke(app, ["check", "--changed", "--json"])
    assert res.exit_code == 0, res.output
    data = json.loads(res.output)
    assert [row["id"] for row in data] == ["beta"]


def test_check_changed_without_snapshot_exits_with_hint(monkeypatch, tmp_path):
    monkeypatch.setenv("WDD_SNAPSHOT_PATH", str(tmp_path / "missing.json"))
    monkeypatch.setattr(
        "win_dev_doctor.cli.discover_checks",
        lambda selected=None, include_deep=False: [_StubCheck("alpha", Status.OK)],
    )
    res = runner.invoke(app, ["check", "--changed"])
    assert res.exit_code == 1
    assert "No previous check snapshot found" in res.output


def test_check_failed_exits_zero_when_all_previous_passed(monkeypatch, tmp_path):
    snap_path = tmp_path / "snap.json"
    monkeypatch.setenv("WDD_SNAPSHOT_PATH", str(snap_path))
    monkeypatch.setattr(
        "win_dev_doctor.cli.discover_checks",
        lambda selected=None, include_deep=False: [_StubCheck("alpha", Status.OK)],
    )
    assert runner.invoke(app, ["check", "--json"]).exit_code == 0
    res = runner.invoke(app, ["check", "--failed"])
    assert res.exit_code == 0, res.output
    assert "No changed or failing checks" in res.output


def test_changed_and_failed_conflict():
    res = runner.invoke(app, ["check", "--changed", "--failed"])
    assert res.exit_code != 0
    plain = " ".join(_ANSI_RE.sub("", res.output).split())
    assert "Choose either --changed or --failed." in plain
