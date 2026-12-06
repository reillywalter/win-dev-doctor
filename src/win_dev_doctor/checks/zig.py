"""Check the Zig compiler toolchain on PATH."""

from __future__ import annotations

import shutil
import subprocess

from win_dev_doctor.models import BaseCheck, CheckResult, Status

_INSTALL_HINT = (
    "Install Zig from https://ziglang.org/download/ (or `winget install zig.zig`) "
    "and ensure `zig` is on PATH."
)


def _zig_version(executable: str) -> str | None:
    try:
        proc = subprocess.run(
            [executable, "version"],
            capture_output=True,
            text=True,
            timeout=5,
            check=False,
        )
    except (OSError, subprocess.SubprocessError):
        return None
    if proc.returncode != 0:
        return None
    output = (proc.stdout or proc.stderr).strip()
    lines = [line.strip() for line in output.splitlines() if line.strip()]
    return lines[0] if lines else None


class ZigCheck(BaseCheck):
    id = "zig"
    name = "Zig"
    category = "toolchain"
    description = "Detect Zig compiler on PATH and report its version."
    order = 39

    def _result(
        self,
        status: Status,
        summary: str,
        details: list[str] | None = None,
        fix_hint: str | None = None,
    ) -> CheckResult:
        return CheckResult(
            check_id=self.id,
            name=self.name,
            category=self.category,
            status=status,
            summary=summary,
            details=details or [],
            fix_hint=fix_hint,
        )

    def run(self) -> CheckResult:
        zig_path = shutil.which("zig")
        if zig_path is None:
            return self._result(
                Status.INFO,
                "Zig is not installed or not on PATH (skipped)",
                fix_hint=_INSTALL_HINT,
            )

        version = _zig_version(zig_path)
        if version is None:
            return self._result(
                Status.WARN,
                "zig was found on PATH but `zig version` could not be read",
                fix_hint="Run `zig version` in a terminal to inspect the installation.",
            )

        return self._result(
            Status.OK,
            f"Zig {version}",
            details=[
                f"version: {version}",
                f"zig: {zig_path}",
            ],
        )
