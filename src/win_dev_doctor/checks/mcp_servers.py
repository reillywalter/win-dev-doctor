"""Check that the programs named in local MCP client configs exist."""

from __future__ import annotations

import os
from typing import Any

from win_dev_doctor.mcp_setup import CLIENTS, read_servers
from win_dev_doctor.models import BaseCheck, CheckResult, Status
from win_dev_doctor.tool_lookup import which_tool


def _missing_command(entry: dict[str, Any]) -> tuple[str | None, bool]:
    """Return (command to report as missing, whether the command could be checked)."""
    command = entry["command"].strip()
    if "$" in command or "%" in command or command.startswith("~"):
        return None, False  # the client fills in variables such as ${workspaceFolder}
    if os.path.dirname(command) and not os.path.isabs(command):
        return None, False  # relative to a folder that only the client knows

    own_env = entry.get("env")
    own_path = own_env.get("PATH") if isinstance(own_env, dict) else None
    if which_tool(command) or (isinstance(own_path, str) and which_tool(command, {"PATH": own_path})):
        return None, True
    if os.path.isabs(command):
        return command, True
    # Never show what follows the program name: arguments can hold tokens.
    program = command.split()[0]
    if program != command and which_tool(program):
        return None, False  # a whole command line; whether that works depends on the client
    return program, True


class McpServersCheck(BaseCheck):
    id = "mcp-servers"
    name = "MCP server commands"
    category = "ai"
    description = (
        "Check that the command of each MCP server in Claude, Cursor, VS Code, Gemini CLI, Continue "
        "and other client configs exists. Never starts a server or shows its arguments."
    )

    def run(self) -> CheckResult:
        problems: list[str] = []
        details: list[str] = []
        checked = 0
        for client_id, spec in CLIENTS.items():
            try:
                servers = read_servers(client_id)
            except FileNotFoundError:
                continue
            except (OSError, ValueError, RecursionError):
                problems.append(f"{spec.name}: config file is not readable or not valid JSON")
                continue
            for name, entry in servers.items():
                if not isinstance(entry, dict) or entry.get("disabled") is True:
                    continue
                command = entry.get("command")
                if not isinstance(command, str) or not command.strip():
                    continue  # a remote server has a URL instead
                missing, was_checked = _missing_command(entry)
                if missing:
                    problems.append(f"{spec.name}: {name}: command not found: {missing}")
                elif was_checked:
                    checked += 1
                else:
                    details.append(f"{spec.name}: {name}: command depends on the client, not checked")

        if problems:
            return CheckResult(
                check_id=self.id,
                name=self.name,
                category=self.category,
                status=Status.WARN,
                summary=f"{len(problems)} MCP config problem(s)",
                details=problems + details,
                fix_hint="Install the missing program, or correct its path in the config of that client.",
            )
        if checked:
            summary = f"{checked} MCP server command(s) found"
        elif details:
            summary = "No MCP server command could be checked"
        else:
            summary = "No local MCP servers configured"
        return CheckResult(
            check_id=self.id,
            name=self.name,
            category=self.category,
            status=Status.OK if checked else Status.INFO,
            summary=summary,
            details=details,
        )
