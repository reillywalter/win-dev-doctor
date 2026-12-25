"""Check Codex CLI availability and user configuration without reading credentials."""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

from win_dev_doctor.models import BaseCheck, CheckResult, Status
from win_dev_doctor.tool_lookup import which_tool

if sys.version_info >= (3, 11):
    import tomllib
else:
    import tomli as tomllib


def _version(exe: str) -> str | None:
    try:
        proc = subprocess.run([exe, "--version"], capture_output=True, text=True, timeout=5, check=True)
    except (OSError, subprocess.SubprocessError, UnicodeError):
        return None
    lines = (proc.stdout.strip() or proc.stderr.strip()).splitlines()
    return lines[0] if lines else None


def _config_status() -> tuple[bool, str]:
    override = os.getenv("CODEX_HOME")
    directory = Path(override).expanduser() if override else Path.home() / ".codex"
    try:
        with (directory / "config.toml").open("rb") as stream:
            tomllib.load(stream)
    except FileNotFoundError:
        return True, "No optional config.toml, using defaults."
    except (ValueError, RecursionError):
        return False, "Invalid UTF-8 or TOML in config.toml."
    except OSError:
        return False, "Could not read config.toml."
    return True, "Valid TOML syntax in config.toml."


class CodexCheck(BaseCheck):
    id = "codex"
    name = "OpenAI Codex CLI"
    category = "ai"
    description = "Check the Codex CLI version and validate the user config.toml syntax."

    def run(self) -> CheckResult:
        exe = which_tool("codex")
        if not exe:
            return CheckResult(self.id, self.name, self.category, Status.INFO, "codex not found on PATH")

        version = _version(exe)
        valid, note = _config_status()
        hints = []
        if not version:
            hints.append("Run codex --version to check the installation.")
        if not valid:
            hints.append("Check the permissions and TOML syntax of the Codex user configuration.")
        return CheckResult(
            check_id=self.id,
            name=self.name,
            category=self.category,
            status=Status.WARN if hints else Status.OK,
            summary=version or "Codex version unavailable",
            details=[note],
            fix_hint=" ".join(hints) or None,
        )
