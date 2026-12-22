"""Check that ~/.ssh/config is readable, safe to use and free of obvious syntax errors."""

from __future__ import annotations

import codecs
import os
import re
import stat
from pathlib import Path

from win_dev_doctor.models import BaseCheck, CheckResult, Status
from win_dev_doctor.user_paths import find_user_path

_MAX_PROBLEM_DETAILS = 5

# `Keyword value` or `Keyword=value`; whitespace around `=` is allowed.
_LINE = re.compile(r"(?P<keyword>[^\s=]+)(?:\s*=\s*|\s+|$)(?P<value>.*)")
_KEYWORD = re.compile(r'("?)[A-Za-z][A-Za-z0-9]*\1')


def _config_path() -> Path:
    """Find ~/.ssh/config even when the profile folder is redirected."""
    return find_user_path(".ssh") / "config"


def _strip_comment(value: str) -> tuple[str, bool]:
    """Return the value without a trailing ` # comment`, and whether a quote stays open."""
    quote = ""
    index = 0
    while index < len(value):
        char = value[index]
        if char == "\\" and value[index + 1 : index + 2] in ('"', "'", "\\"):
            index += 1
        elif quote:
            if char == quote:
                quote = ""
        elif char in "\"'":
            quote = char
        elif char == "#" and (index == 0 or value[index - 1].isspace()):
            return value[:index].strip(), False
        index += 1
    return value.strip(), bool(quote)


def find_syntax_problems(content: str) -> list[tuple[int, str]]:
    """Return `(line_number, problem)` for lines that ssh cannot parse.

    Problems name the option only, never its value: host names and user names are private.
    """
    problems: list[tuple[int, str]] = []
    for line_number, raw_line in enumerate(content.split("\n"), start=1):
        line = raw_line.strip()
        if not line or line.startswith("#"):
            continue
        match = _LINE.fullmatch(line)
        if match is None or not _KEYWORD.fullmatch(match["keyword"]):
            problems.append((line_number, "does not start with an option name"))
            continue
        keyword = match["keyword"]
        value, open_quote = _strip_comment(match["value"])
        if not value:
            problems.append((line_number, f"{keyword} has no value"))
        elif open_quote:
            problems.append((line_number, f"{keyword} has an unclosed quote"))
    return problems


def _permission_problem(path: Path) -> str | None:
    """Apply the POSIX rule that makes ssh stop with "Bad owner or permissions"."""
    if os.name != "posix":
        return None
    info = path.stat()
    if info.st_uid not in (0, os.getuid()):
        return "is owned by another user"
    if stat.S_IMODE(info.st_mode) & 0o022:
        return "is writable by other users"
    return None


class SshConfigCheck(BaseCheck):
    id = "ssh-config"
    name = "SSH Client Config"
    category = "toolchain"
    description = "Check that ~/.ssh/config is readable, safe to use and has no obvious syntax errors."
    order = 41

    def _result(
        self, status: Status, summary: str, details: list[str] | None = None, fix_hint: str | None = None
    ) -> CheckResult:
        return CheckResult(
            self.id, self.name, self.category, status, summary, details or [], fix_hint=fix_hint
        )

    def run(self) -> CheckResult:
        path = _config_path()
        try:
            raw = path.read_bytes()
            permission = _permission_problem(path)
        except FileNotFoundError:
            return self._result(Status.INFO, "No ~/.ssh/config file (optional)")
        except OSError as exc:
            return self._result(
                Status.WARN,
                "~/.ssh/config cannot be read",
                [exc.strerror or type(exc).__name__],
                "Make ~/.ssh/config a regular file that your user can read.",
            )

        # Windows PowerShell 5.1 writes UTF-16 with `>` and a BOM with `-Encoding utf8`; ssh rejects both.
        if b"\0" in raw or raw.startswith(codecs.BOM_UTF8):
            encoding = "UTF-16 or binary" if b"\0" in raw else "UTF-8 with a BOM"
            return self._result(
                Status.WARN,
                f"~/.ssh/config is not plain text that ssh can read ({encoding})",
                fix_hint="Save ~/.ssh/config again as UTF-8 without a BOM.",
            )

        problems = find_syntax_problems(raw.decode("utf-8", errors="replace"))
        if not problems and permission is None:
            return self._result(Status.OK, "~/.ssh/config is readable and has no obvious syntax errors")

        summaries: list[str] = []
        details: list[str] = []
        hints: list[str] = []
        if permission is not None:
            summaries.append(f"~/.ssh/config {permission}, so ssh refuses to use it")
            hints.append("Run `chown $USER ~/.ssh/config` and `chmod 600 ~/.ssh/config`.")
        if problems:
            summaries.append(f"~/.ssh/config has {len(problems)} line(s) with syntax errors")
            details += [f"Line {number} {problem}" for number, problem in problems[:_MAX_PROBLEM_DETAILS]]
            if len(problems) > _MAX_PROBLEM_DETAILS:
                details.append(f"... and {len(problems) - _MAX_PROBLEM_DETAILS} more line(s)")
            hints.append("Fix these lines (expected `Option value`), then test with `ssh -G <host>`.")
        return self._result(Status.WARN, "; ".join(summaries), details, " ".join(hints))
