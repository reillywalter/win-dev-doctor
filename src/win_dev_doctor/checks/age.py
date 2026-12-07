"""Check that age is on PATH."""

from __future__ import annotations

import shutil
import subprocess

from win_dev_doctor.models import BaseCheck, CheckResult, Status


def _age_version() -> str | None:
    try:
        proc = subprocess.run(
            ["age", "--version"],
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


class AgeCheck(BaseCheck):
    id = "age"
    name = "age"
    category = "toolchain"
    description = "Check whether age is on PATH and report its version."
    order = 59

    def run(self) -> CheckResult:
        if not shutil.which("age"):
            return CheckResult(
                check_id=self.id,
                name=self.name,
                category=self.category,
                status=Status.INFO,
                summary="age is not installed or not on PATH (skipped)",
                fix_hint="Install age and ensure its executable directory is on PATH.",
            )

        version = _age_version()
        if version is None:
            return CheckResult(
                check_id=self.id,
                name=self.name,
                category=self.category,
                status=Status.WARN,
                summary="age is on PATH but `age --version` could not be read",
                fix_hint="Run `age --version` in a terminal to see the error, or reinstall age.",
            )

        return CheckResult(
            check_id=self.id,
            name=self.name,
            category=self.category,
            status=Status.OK,
            summary=f"age is installed ({version})",
        )
