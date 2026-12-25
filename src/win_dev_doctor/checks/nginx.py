"""Check for nginx on PATH without starting the server."""

from __future__ import annotations

import shutil
import subprocess

from win_dev_doctor.models import BaseCheck, CheckResult, Status


def _nginx_version(executable: str) -> str | None:
    try:
        proc = subprocess.run(
            [executable, "-v"], capture_output=True, text=True, errors="replace", timeout=3, check=False
        )
    except (OSError, subprocess.SubprocessError):
        return None
    if proc.returncode != 0:
        return None
    # nginx normally writes its version to stderr, even on success.
    for stream in (proc.stderr, proc.stdout):
        for line in stream.splitlines():
            if line.startswith("nginx version:"):
                return line.removeprefix("nginx version:").strip() or None
    return None


class NginxCheck(BaseCheck):
    id = "nginx"
    name = "nginx"
    category = "toolchain"
    description = "Check whether nginx is on PATH and report its version."
    order = 55

    def run(self) -> CheckResult:
        executable = shutil.which("nginx")
        if not executable:
            return CheckResult(
                check_id=self.id,
                name=self.name,
                category=self.category,
                status=Status.INFO,
                summary="nginx is not installed or not on PATH (skipped)",
            )

        version = _nginx_version(executable)
        if not version:
            return CheckResult(
                check_id=self.id,
                name=self.name,
                category=self.category,
                status=Status.WARN,
                summary="nginx is on PATH but its version could not be read",
                fix_hint="Run `nginx -v` in a terminal and check which nginx executable is on PATH.",
            )

        return CheckResult(
            check_id=self.id,
            name=self.name,
            category=self.category,
            status=Status.OK,
            summary=f"nginx is installed ({version})",
        )
