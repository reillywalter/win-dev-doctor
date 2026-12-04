"""Check GitHub CLI installation and authentication status."""

from __future__ import annotations

import shutil
import subprocess

from win_dev_doctor.models import BaseCheck, CheckResult, Status


def _auth_status() -> tuple[bool, str] | None:
    """Return (authenticated, output), or None when the command cannot be run."""
    try:
        proc = subprocess.run(
            ["gh", "auth", "status"],
            capture_output=True,
            text=True,
            timeout=3,
            check=False,
        )
    except (OSError, subprocess.SubprocessError):
        return None
    output = (proc.stdout or "") + (proc.stderr or "")
    return proc.returncode == 0, output.strip()


class GhCliCheck(BaseCheck):
    id = "gh-cli"
    name = "GitHub CLI"
    category = "toolchain"
    description = "Check whether gh is installed and authenticated with GitHub."
    order = 36

    def run(self) -> CheckResult:
        if not shutil.which("gh"):
            return CheckResult(
                check_id=self.id,
                name=self.name,
                category=self.category,
                status=Status.INFO,
                summary="GitHub CLI (gh) is not installed or not on PATH (skipped)",
                fix_hint="Install gh from https://cli.github.com/ if you use GitHub from the terminal.",
            )

        auth = _auth_status()
        if auth is None:
            return CheckResult(
                check_id=self.id,
                name=self.name,
                category=self.category,
                status=Status.WARN,
                summary="GitHub CLI authentication status could not be read",
                fix_hint="Run `gh auth status` manually; authenticate with `gh auth login` if needed.",
            )

        authenticated, output = auth
        if authenticated:
            return CheckResult(
                check_id=self.id,
                name=self.name,
                category=self.category,
                status=Status.OK,
                summary="GitHub CLI is authenticated",
            )

        details = [line for line in output.splitlines() if line.strip()][:5]
        return CheckResult(
            check_id=self.id,
            name=self.name,
            category=self.category,
            status=Status.WARN,
            summary="GitHub CLI is not authenticated",
            details=details,
            fix_hint="Run `gh auth login`, then verify with `gh auth status`.",
        )
