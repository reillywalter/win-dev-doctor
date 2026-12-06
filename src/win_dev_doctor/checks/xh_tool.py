"""Check that xh (HTTP client) is on PATH."""

from __future__ import annotations

import shutil
import subprocess

from win_dev_doctor.models import BaseCheck, CheckResult, Status


def _xh_version() -> str | None:
    try:
        proc = subprocess.run(
            ["xh", "--version"],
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


class XhCheck(BaseCheck):
    id = "xh"
    name = "xh"
    category = "toolchain"
    description = "Check whether xh (HTTP client) is on PATH and report its version."
    order = 59

    def run(self) -> CheckResult:
        if not shutil.which("xh"):
            return CheckResult(
                check_id=self.id,
                name=self.name,
                category=self.category,
                status=Status.INFO,
                summary="xh is not installed or not on PATH (skipped)",
                fix_hint="Install xh with `winget install ducaale.xh`.",
            )

        version = _xh_version()
        if version is None:
            return CheckResult(
                check_id=self.id,
                name=self.name,
                category=self.category,
                status=Status.WARN,
                summary="xh is on PATH but `xh --version` could not be read",
                fix_hint="Run `xh --version` in a terminal to see the error, or reinstall xh.",
            )

        return CheckResult(
            check_id=self.id,
            name=self.name,
            category=self.category,
            status=Status.OK,
            summary=f"xh is installed ({version})",
        )
