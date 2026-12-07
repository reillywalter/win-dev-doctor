"""Check that Trivy is on PATH."""

from __future__ import annotations

import shutil
import subprocess

from win_dev_doctor.models import BaseCheck, CheckResult, Status


def _trivy_version() -> str | None:
    try:
        proc = subprocess.run(
            ["trivy", "--version"],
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


class TrivyCheck(BaseCheck):
    id = "trivy"
    name = "trivy"
    category = "toolchain"
    description = "Check whether Trivy is on PATH and report its version."
    order = 57

    def run(self) -> CheckResult:
        if not shutil.which("trivy"):
            return CheckResult(
                check_id=self.id,
                name=self.name,
                category=self.category,
                status=Status.INFO,
                summary="trivy is not installed or not on PATH (skipped)",
                fix_hint="Install Trivy and ensure its executable directory is on PATH.",
            )

        version = _trivy_version()
        if version is None:
            return CheckResult(
                check_id=self.id,
                name=self.name,
                category=self.category,
                status=Status.WARN,
                summary="trivy is on PATH but `trivy --version` could not be read",
                fix_hint="Run `trivy --version` in a terminal to see the error, or reinstall Trivy.",
            )

        return CheckResult(
            check_id=self.id,
            name=self.name,
            category=self.category,
            status=Status.OK,
            summary=f"trivy is installed ({version})",
        )
