"""Check that pyenv (pyenv-win) is on PATH."""

from __future__ import annotations

import shutil
import subprocess

from win_dev_doctor.models import BaseCheck, CheckResult, Status


def _pyenv_version() -> str | None:
    try:
        proc = subprocess.run(
            ["pyenv", "--version"],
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


class PyenvCheck(BaseCheck):
    id = "pyenv"
    name = "pyenv"
    category = "toolchain"
    description = "Check whether pyenv-win is on PATH and report its version."
    order = 49

    def run(self) -> CheckResult:
        if not shutil.which("pyenv"):
            return CheckResult(
                check_id=self.id,
                name=self.name,
                category=self.category,
                status=Status.INFO,
                summary="pyenv is not installed or not on PATH (skipped)",
                fix_hint="If you manage multiple Python versions, install pyenv-win.",
            )

        version = _pyenv_version()
        if version is None:
            return CheckResult(
                check_id=self.id,
                name=self.name,
                category=self.category,
                status=Status.WARN,
                summary="pyenv is on PATH but `pyenv --version` could not be read",
                fix_hint="Run `pyenv --version` in a terminal to see the error, or reinstall pyenv-win.",
            )

        return CheckResult(
            check_id=self.id,
            name=self.name,
            category=self.category,
            status=Status.OK,
            summary=f"pyenv is installed ({version})",
        )
