"""Check whether Windows Long Paths (>260 chars) are enabled in the registry."""

from __future__ import annotations

import sys

from win_dev_doctor.models import BaseCheck, CheckResult, Status


def is_long_paths_enabled() -> bool | None:
    """Return True/False from HKLM registry, or None if unavailable."""
    if sys.platform != "win32":
        return None
    try:
        import winreg

        key_path = r"SYSTEM\CurrentControlSet\Control\FileSystem"
        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, key_path) as key:
            value, _ = winreg.QueryValueEx(key, "LongPathsEnabled")
            return bool(value == 1)
    except OSError:
        return None


class LongPathsCheck(BaseCheck):
    id = "long-paths"
    name = "Windows Long Paths"
    category = "windows"
    description = "Verify Win32 LongPathsEnabled registry setting (prevents MAX_PATH 260-char errors)."
    order = 20

    def run(self) -> CheckResult:
        if sys.platform != "win32":
            return CheckResult(
                check_id=self.id,
                name=self.name,
                category=self.category,
                status=Status.INFO,
                summary="Skipped (Windows-only)",
            )

        enabled = is_long_paths_enabled()
        if enabled is None:
            return CheckResult(
                check_id=self.id,
                name=self.name,
                category=self.category,
                status=Status.INFO,
                summary="Registry key unavailable or access restricted",
            )
        if enabled:
            return CheckResult(
                check_id=self.id,
                name=self.name,
                category=self.category,
                status=Status.OK,
                summary="Long paths (>260 chars) are enabled",
            )
        return CheckResult(
            check_id=self.id,
            name=self.name,
            category=self.category,
            status=Status.WARN,
            summary="Long paths are DISABLED (can break node_modules, cargo, pip, git)",
            fix_hint=(
                'Run in Admin PowerShell: Set-ItemProperty '
                '-Path "HKLM:\\SYSTEM\\CurrentControlSet\\Control\\FileSystem" '
                '-Name "LongPathsEnabled" -Value 1'
            ),
        )
