from pathlib import Path

from win_dev_doctor.checks import defender
from win_dev_doctor.models import Status


def _run(monkeypatch, exclusions, folders):
    reason = "" if exclusions is not None else "Could not read Defender exclusions"
    monkeypatch.setattr(defender.sys, "platform", "win32")
    monkeypatch.setattr(defender, "_read_exclusions", lambda: (exclusions, reason))
    monkeypatch.setattr(defender, "_dev_folders", lambda: folders)
    return defender.DefenderExclusionsCheck().run()


def test_parent_exclusion_covers_subfolder(monkeypatch):
    result = _run(monkeypatch, [r"C:\dev"], [Path(r"C:\dev\repos")])
    assert result.status == Status.OK


def test_missing_exclusion_warns_with_fix_hint(monkeypatch):
    result = _run(monkeypatch, [], [Path(r"C:\dev")])
    assert result.status == Status.WARN
    assert "Add-MpPreference" in (result.fix_hint or "")


def test_similar_folder_name_is_not_a_match(monkeypatch):
    result = _run(monkeypatch, [r"C:\dev"], [Path(r"C:\dev2")])
    assert result.status == Status.WARN


def test_unreadable_exclusions_is_info(monkeypatch):
    result = _run(monkeypatch, None, [Path(r"C:\dev")])
    assert result.status == Status.INFO


def test_no_dev_folders_is_info(monkeypatch):
    result = _run(monkeypatch, [], [])
    assert result.status == Status.INFO


def test_non_windows_skips_without_calling_powershell(monkeypatch):
    monkeypatch.setattr(defender.sys, "platform", "linux")

    def fail_if_called():
        raise AssertionError("Defender should not be queried off Windows")

    monkeypatch.setattr(defender, "_read_exclusions", fail_if_called)
    result = defender.DefenderExclusionsCheck().run()
    assert result.status == Status.INFO
    assert result.summary == "Skipped (Windows-only)"