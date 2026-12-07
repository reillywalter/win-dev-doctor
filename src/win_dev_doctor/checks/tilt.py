"""Check that Tilt is on PATH."""

from __future__ import annotations

import shutil
import subprocess

from win_dev_doctor.models import BaseCheck, CheckResult, Status


def _tilt_version() -> str | None:
    try:
        proc = subprocess.run(
            ["tilt", "version"],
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


class TiltCheck(BaseCheck):
    id = "tilt"
    name = "tilt"
    category = "toolchain"
    description = "Check whether Tilt is on PATH and report its version."
    order = 56

    def run(self) -> CheckResult:
        if not shutil.which("tilt"):
            return CheckResult(
                check_id=self.id,
                name=self.name,
                category=self.category,
                status=Status.INFO,
                summary="tilt is not installed or not on PATH (skipped)",
                fix_hint="Install Tilt and ensure its executable directory is on PATH.",
            )

        version = _tilt_version()
        if version is None:
            return CheckResult(
                check_id=self.id,
                name=self.name,
                category=self.category,
                status=Status.WARN,
                summary="tilt is on PATH but `tilt version` could not be read",
                fix_hint="Run `tilt version` in a terminal to see the error, or reinstall Tilt.",
            )

        return CheckResult(
            check_id=self.id,
            name=self.name,
            category=self.category,
            status=Status.OK,
            summary=f"tilt is installed ({version})",
        )
