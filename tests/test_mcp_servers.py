from __future__ import annotations

import json
import sys
from collections.abc import Callable
from pathlib import Path
from typing import Any

import pytest

from win_dev_doctor.checks.mcp_servers import McpServersCheck
from win_dev_doctor.mcp_setup import CLIENTS, resolve_client_path
from win_dev_doctor.models import CheckResult, Status

SECRET = "fictional-token"
Configure = Callable[..., Path]


@pytest.fixture
def configure(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Configure:
    """Give the test an empty home, project folder and PATH, and return a config writer."""
    home, project, bin_dir = tmp_path / "home", tmp_path / "project", tmp_path / "bin"
    for folder in (home, project, bin_dir):
        folder.mkdir()
    monkeypatch.setenv("HOME", str(home))
    monkeypatch.setenv("USERPROFILE", str(home))
    monkeypatch.setenv("APPDATA", str(home / "AppData" / "Roaming"))
    monkeypatch.delenv("XDG_CONFIG_HOME", raising=False)
    monkeypatch.setenv("PATH", str(bin_dir))
    monkeypatch.chdir(project)
    _program(bin_dir, "npx")

    def write(client_id: str, text: str | None = None, **servers: Any) -> Path:
        path = resolve_client_path(client_id)
        path.parent.mkdir(parents=True, exist_ok=True)
        content = json.dumps({CLIENTS[client_id].root_key: servers}) if text is None else text
        path.write_text(content, encoding="utf-8")
        return bin_dir

    return write


def _program(folder: Path, name: str) -> Path:
    path = folder / (f"{name}.exe" if sys.platform == "win32" else name)
    path.write_text("", encoding="utf-8")
    path.chmod(0o755)
    return path


def _run() -> CheckResult:
    result = McpServersCheck().run()
    assert SECRET not in json.dumps(result.to_dict())
    return result


def test_no_configs(configure: Configure) -> None:
    result = _run()
    assert result.status == Status.INFO
    assert result.summary == "No local MCP servers configured"


@pytest.mark.parametrize("client_id", list(CLIENTS))
def test_found_and_missing_command_in_each_client(configure: Configure, client_id: str) -> None:
    configure(client_id, files={"command": "npx", "args": ["--key", SECRET]})
    result = _run()
    assert result.status == Status.OK
    assert result.summary == "1 MCP server command(s) found"

    configure(client_id, files={"command": "npx"}, notes={"command": "gone-tool", "env": {"KEY": SECRET}})
    result = _run()
    assert result.status == Status.WARN
    assert result.details == [f"{CLIENTS[client_id].name}: notes: command not found: gone-tool"]
    assert result.fix_hint


def test_absolute_paths(configure: Configure, tmp_path: Path) -> None:
    folder = tmp_path / "with space"
    folder.mkdir()
    program = _program(folder, "server")
    for command in (program, program.with_suffix("")):  # the suffix is optional on Windows
        configure("cursor", files={"command": str(command)})
        assert _run().status == Status.OK

    gone = str(folder / "gone")
    configure("cursor", files={"command": gone})
    assert _run().details == [f"Cursor: files: command not found: {gone}"]


def test_windows_path_without_the_suffix(
    configure: Configure, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    script = tmp_path / "npx.cmd"
    script.write_text("", encoding="utf-8")
    configure("cursor", files={"command": str(script.with_suffix(""))})
    monkeypatch.setattr("win_dev_doctor.tool_lookup._candidates", lambda name: [f"{name}.exe", f"{name}.cmd"])
    monkeypatch.setattr("win_dev_doctor.tool_lookup._is_executable", lambda path: Path(path).is_file())
    assert _run().status == Status.OK


def test_command_on_the_path_that_the_entry_sets(configure: Configure, tmp_path: Path) -> None:
    folder = tmp_path / "own"
    folder.mkdir()
    _program(folder, "own-tool")
    configure("cursor", files={"command": "own-tool", "env": {"PATH": str(folder)}})
    assert _run().status == Status.OK


@pytest.mark.parametrize(
    "command",
    [
        "${workspaceFolder}/server",
        "${input:program}",
        "%APPDATA%\\server.exe",
        "~/server",
        "./server",
        f"npx --key {SECRET}",
    ],
)
def test_commands_that_only_the_client_can_resolve_are_not_called_missing(
    configure: Configure, command: str
) -> None:
    configure("vscode", files={"command": command})
    result = _run()
    assert result.status == Status.INFO
    assert result.summary == "No MCP server command could be checked"
    assert result.details == ["VS Code (.vscode/mcp.json): files: command depends on the client, not checked"]


def test_missing_command_line_shows_only_the_program(configure: Configure) -> None:
    configure("cursor", files={"command": f"gone-tool --key {SECRET}"})
    assert _run().details == ["Cursor: files: command not found: gone-tool"]


def test_remote_disabled_and_malformed_entries_are_skipped(configure: Configure) -> None:
    configure(
        "cline",
        json.dumps(
            {
                "mcpServers": {
                    "remote": {"url": "https://example.com/mcp"},
                    "off": {"command": "gone-tool", "disabled": True},
                    "empty": {"command": " "},
                    "odd": "not an object",
                }
            }
        ),
    )
    assert _run().status == Status.INFO


def test_comments_and_trailing_commas_are_valid(configure: Configure) -> None:
    configure("vscode", '{\n  // my servers\n  "servers": {"files": {"command": "npx",},},\n}')
    assert _run().status == Status.OK


@pytest.mark.parametrize("text", ["{", "[]", '{"mcpServers": []}'])
def test_broken_config_warns_and_other_clients_are_still_checked(configure: Configure, text: str) -> None:
    configure("cursor", text)
    configure("gemini-cli", files={"command": "gone-tool"})
    assert _run().details == [
        "Cursor: config file is not readable or not valid JSON",
        "Gemini CLI: files: command not found: gone-tool",
    ]
