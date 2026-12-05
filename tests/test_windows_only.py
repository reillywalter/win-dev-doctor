"""Platform-specific behavior for Windows-only checks."""

from __future__ import annotations

import pytest

from win_dev_doctor.checks import long_paths, wsl
from win_dev_doctor.models import Status


@pytest.mark.parametrize(
    "module, check_cls",
    [(long_paths, long_paths.LongPathsCheck), (wsl, wsl.WslCheck)],
)
def test_windows_only_checks_skip_cleanly_off_windows(monkeypatch, module, check_cls) -> None:
    monkeypatch.setattr(module.sys, "platform", "darwin")
    result = check_cls().run()
    assert result.status is Status.INFO
    assert result.summary == "Skipped (Windows-only)"
