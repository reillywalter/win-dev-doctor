"""Check the Go toolchain and GOPATH bin directory on PATH."""

from __future__ import annotations

import os
import shutil
import subprocess
from pathlib import Path

from win_dev_doctor.models import BaseCheck, CheckResult, Status

_ENV_KEYS = ("GOPATH", "GOMODCACHE", "GOROOT")


def _go_version() -> str | None:
    try:
        proc = subprocess.run(
            ["go", "version"],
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


def _go_env() -> dict[str, str] | None:
    try:
        proc = subprocess.run(
            ["go", "env", *_ENV_KEYS],
            capture_output=True,
            text=True,
            timeout=3,
            check=False,
        )
    except (OSError, subprocess.SubprocessError):
        return None
    if proc.returncode != 0:
        return None
    values = proc.stdout.splitlines()
    if len(values) != len(_ENV_KEYS):
        return None
    return dict(zip(_ENV_KEYS, (value.strip() for value in values), strict=True))


def missing_gopath_bins(gopath: str, path_value: str) -> list[str]:
    """Return GOPATH/bin directories absent from PATH, preserving GOPATH order."""
    path_entries = {
        os.path.normcase(os.path.normpath(os.path.expanduser(entry.strip())))
        for entry in path_value.split(os.pathsep)
        if entry.strip()
    }
    missing: list[str] = []
    for root in gopath.split(os.pathsep):
        if not root.strip():
            continue
        bin_dir = Path(root.strip()).expanduser() / "bin"
        normalized = os.path.normcase(os.path.normpath(str(bin_dir)))
        if normalized not in path_entries:
            missing.append(str(bin_dir))
    return missing


class GolangCheck(BaseCheck):
    id = "golang"
    name = "Go Toolchain"
    category = "toolchain"
    description = "Check Go version, GOPATH/GOMODCACHE/GOROOT, and whether GOPATH/bin is on PATH."
    order = 34

    def run(self) -> CheckResult:
        if not shutil.which("go"):
            return CheckResult(
                check_id=self.id,
                name=self.name,
                category=self.category,
                status=Status.INFO,
                summary="Go is not installed or not on PATH (skipped)",
                fix_hint="Install Go from https://go.dev/dl/ and ensure `go` is on PATH.",
            )

        version = _go_version()
        env = _go_env()
        if version is None or env is None or not all(env.values()):
            return CheckResult(
                check_id=self.id,
                name=self.name,
                category=self.category,
                status=Status.WARN,
                summary="Go was found but its version or environment could not be read",
                fix_hint=(
                    "Run `go version` and `go env GOPATH GOMODCACHE GOROOT` "
                    "to inspect the installation."
                ),
            )

        details = [version, *(f"{key}={value}" for key, value in env.items())]
        missing = missing_gopath_bins(env["GOPATH"], os.environ.get("PATH", ""))
        if missing:
            commands = "; ".join(f"Add {folder} to PATH" for folder in missing)
            return CheckResult(
                check_id=self.id,
                name=self.name,
                category=self.category,
                status=Status.WARN,
                summary=f"{len(missing)} GOPATH bin director(ies) missing from PATH",
                details=details + [f"Missing PATH entry: {folder}" for folder in missing],
                fix_hint=commands,
            )

        return CheckResult(
            check_id=self.id,
            name=self.name,
            category=self.category,
            status=Status.OK,
            summary=f"{version}; GOPATH/bin is on PATH",
            details=details,
        )
