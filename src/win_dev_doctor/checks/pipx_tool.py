"""Check that pipx is on PATH."""

from __future__ import annotations

import shutil
import subprocess

from win_dev_doctor.models import BaseCheck, CheckResult, Status


def _pipx_version() -> str | None:
    try:
        proc = subprocess.run(
            ["pipx", "--version"],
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


class PipxCheck(BaseCheck):
    id = "pipx"
    name = "pipx"
    category = "toolchain"
    description = "Check whether pipx is on PATH and report its version."
    order = 43

    def run(self) -> CheckResult:
        if not shutil.which("pipx"):
            return CheckResult(
                check_id=self.id,
                name=self.name,
                category=self.category,
                status=Status.INFO,
                summary="pipx is not installed or not on PATH (skipped)",
                fix_hint="Install pipx with `python -m pip install --user pipx`.",
            )

        version = _pipx_version()
        if version is None:
            return CheckResult(
                check_id=self.id,
                name=self.name,
                category=self.category,
                status=Status.WARN,
                summary="pipx is on PATH but `pipx --version` could not be read",
                fix_hint="Run `pipx --version` in a terminal to see the error, or reinstall pipx.",
            )

        return CheckResult(
            check_id=self.id,
            name=self.name,
            category=self.category,
            status=Status.OK,
            summary=f"pipx is installed ({version})",
        )
