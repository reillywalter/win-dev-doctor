"""Check that sops is on PATH."""

from __future__ import annotations

import shutil
import subprocess

from win_dev_doctor.models import BaseCheck, CheckResult, Status


def _sops_version() -> str | None:
    try:
        proc = subprocess.run(
            ["sops", "--version"],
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


class SopsCheck(BaseCheck):
    id = "sops"
    name = "sops"
    category = "toolchain"
    description = "Check whether sops is on PATH and report its version."
    order = 58

    def run(self) -> CheckResult:
        if not shutil.which("sops"):
            return CheckResult(
                check_id=self.id,
                name=self.name,
                category=self.category,
                status=Status.INFO,
                summary="sops is not installed or not on PATH (skipped)",
                fix_hint="Install sops and ensure its executable directory is on PATH.",
            )

        version = _sops_version()
        if version is None:
            return CheckResult(
                check_id=self.id,
                name=self.name,
                category=self.category,
                status=Status.WARN,
                summary="sops is on PATH but `sops --version` could not be read",
                fix_hint="Run `sops --version` in a terminal to see the error, or reinstall sops.",
            )

        return CheckResult(
            check_id=self.id,
            name=self.name,
            category=self.category,
            status=Status.OK,
            summary=f"sops is installed ({version})",
        )
