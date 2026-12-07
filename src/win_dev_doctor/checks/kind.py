"""Check that kind is on PATH."""

from __future__ import annotations

import shutil
import subprocess

from win_dev_doctor.models import BaseCheck, CheckResult, Status


def _kind_version() -> str | None:
    try:
        proc = subprocess.run(
            ["kind", "version"],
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


class KindCheck(BaseCheck):
    id = "kind"
    name = "kind"
    category = "toolchain"
    description = "Check whether kind (Kubernetes in Docker) is on PATH and report its version."
    order = 60

    def run(self) -> CheckResult:
        if not shutil.which("kind"):
            return CheckResult(
                check_id=self.id,
                name=self.name,
                category=self.category,
                status=Status.INFO,
                summary="kind is not installed or not on PATH (skipped)",
                fix_hint="Install kind and ensure its executable directory is on PATH.",
            )

        version = _kind_version()
        if version is None:
            return CheckResult(
                check_id=self.id,
                name=self.name,
                category=self.category,
                status=Status.WARN,
                summary="kind is on PATH but `kind version` could not be read",
                fix_hint="Run `kind version` in a terminal to see the error, or reinstall kind.",
            )

        return CheckResult(
            check_id=self.id,
            name=self.name,
            category=self.category,
            status=Status.OK,
            summary=f"kind is installed ({version})",
        )
