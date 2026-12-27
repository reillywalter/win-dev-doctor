"""Check that Meson is on PATH."""

from __future__ import annotations

import shutil
import subprocess

from win_dev_doctor.models import BaseCheck, CheckResult, Status


def _meson_version() -> str | None:
    try:
        proc = subprocess.run(
            ["meson", "--version"],
            capture_output=True,
            text=True,
            timeout=3,
            check=False,
        )
    except (OSError, subprocess.SubprocessError):
        return None
    if proc.returncode != 0:
        return None
    output = (proc.stdout or proc.stderr).strip()
    return output.splitlines()[0] if output else None


class MesonCheck(BaseCheck):
    id = "meson"
    name = "Meson"
    category = "toolchain"
    description = "Check whether Meson is on PATH and report its version."
    order = 43

    def run(self) -> CheckResult:
        if not shutil.which("meson"):
            return CheckResult(
                check_id=self.id,
                name=self.name,
                category=self.category,
                status=Status.INFO,
                summary="meson is not installed or not on PATH (skipped)",
                fix_hint="Install Meson and ensure its executable directory is on PATH.",
            )

        version = _meson_version()
        if version is None:
            return CheckResult(
                check_id=self.id,
                name=self.name,
                category=self.category,
                status=Status.WARN,
                summary="meson is on PATH but `meson --version` could not be read",
                fix_hint="Run `meson --version` in a terminal to see the error, or reinstall Meson.",
            )

        return CheckResult(
            check_id=self.id,
            name=self.name,
            category=self.category,
            status=Status.OK,
            summary=f"meson is installed ({version})",
        )
