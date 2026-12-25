"""Report Claude Code availability and check the optional user settings file."""

from __future__ import annotations

import json
import os
import shutil
import subprocess
from pathlib import Path

from win_dev_doctor.models import BaseCheck, CheckResult, Status


class ClaudeCheck(BaseCheck):
    id = "claude"
    name = "Claude Code"
    category = "ai"
    description = "Check the Claude Code CLI version and validate user settings.json syntax."

    def run(self) -> CheckResult:
        exe = shutil.which("claude")
        if not exe:
            return CheckResult(self.id, self.name, self.category, Status.INFO, "claude not found on PATH")

        problems = []
        note = ""
        try:
            proc = subprocess.run(
                [exe, "--version"], capture_output=True, text=True, timeout=5, check=True
            )
            version = (proc.stdout.strip() or proc.stderr.strip()).splitlines()[0]
        except (OSError, subprocess.SubprocessError, UnicodeError, IndexError):
            version = "Claude Code version unavailable"
            problems.append("Could not read the version from claude --version.")

        config_dir = os.getenv("CLAUDE_CONFIG_DIR")
        directory = Path(config_dir).expanduser() if config_dir else Path.home() / ".claude"
        settings = directory / "settings.json"
        try:
            data = json.loads(settings.read_text(encoding="utf-8-sig"))
        except FileNotFoundError:
            note = "No optional user settings.json."
        except json.JSONDecodeError as exc:
            problems.append(f"Invalid JSON in settings.json at line {exc.lineno}, column {exc.colno}.")
        except (OSError, UnicodeError, RecursionError, ValueError):
            problems.append("Could not read settings.json as UTF-8 JSON.")
        else:
            note = "User settings.json is valid JSON."
            if not isinstance(data, dict):
                problems.append("Expected a JSON object in settings.json.")

        return CheckResult(
            self.id,
            self.name,
            self.category,
            Status.WARN if problems else Status.OK,
            version,
            details=problems or [note],
        )
