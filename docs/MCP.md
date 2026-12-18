# MCP server reference

Run `wdd mcp` over standard input and output, or let your client launch it
using a [client configuration](#client-configuration) below. For a client
that needs HTTP, start `wdd mcp --transport http` and connect to
`http://127.0.0.1:8765/mcp`. The default HTTP listener is local to your machine.

## Tools

The two flags below are the annotations returned by `tools/list`. Review
the target of a destructive action before approving it. In particular,
`kill_port` and `rollback_last_fix` have no preview option.

| Tool | `readOnlyHint` | `destructiveHint` | What it does |
| --- | --- | --- | --- |
| `run_health_check` | true | false | Run diagnostics. Limit `only` to comma-separated check IDs to narrow the results. |
| `inspect_path` | true | false | Find missing or duplicate PATH entries and shadowed executables. |
| `list_ports` | true | false | List listening TCP ports and their owners. Filter by `port` or set `all_ports` for the full list. |
| `kill_port` | false | true | Stop the process listening on the required `port`. The optional `force` flag skips graceful termination. |
| `scan_caches` | true | false | Report developer cache paths and sizes. |
| `clean_caches` | false | true | Preview by default. An empty `targets` list selects every detected cache. Set `dry_run` to false to delete files. |
| `preview_fixes` | true | false | Show proposed changes to user PATH and Git settings. |
| `fix_environment` | false | true | Preview changes unless `dry_run` is false. Use `fix_path` and `fix_git` to select the changes. |
| `rollback_last_fix` | false | true | Restore user PATH and Git settings from the most recent fix backup. |
| `generate_report` | false | false | Return Markdown or HTML. Supplying `output_path` writes a file and can overwrite an existing report. |
| `setup_mcp_client` | false | true | Preview registration for a required `client` ID. Set `dry_run` to false to apply it. |

For example, to check a busy port first, call `list_ports` with
`{"port": 3000}` and review the process name and PID.

## Resources and prompts

Use `resources/list` for discovery and `resources/read` with one of these URIs:

- `wdd://report` returns the full diagnostic report as JSON.
- `win-dev-doctor://report` returns Markdown with check results and fix hints.
- `win-dev-doctor://path` returns a PATH audit as JSON.

Clients that support `prompts/list` and `prompts/get` can offer these prompts:

- `troubleshoot-port` identifies the listener and explains the options before stopping it.
- `fix-windows-path` inspects PATH and previews repairs with Git changes disabled.
- `clean-dev-disk` compares cache sizes and previews cleanup for selected caches.

## Client configuration

Use the client ID from the table to preview setup, for example
`wdd setup --client cursor --dry-run`. Omit `--dry-run` to register the
server. The default launcher is `uvx`. Use `--runner wdd` for a local
installation. See [supported clients](../README.md#supported-mcp-clients)
for Windows configuration paths.

| Client | Client ID | JSON example |
| --- | --- | --- |
| Claude Desktop | `claude-desktop` | [Shared](#shared) |
| Claude Code | `claude-code` | [Shared](#shared) |
| Cursor | `cursor` | [Shared](#shared) |
| Windsurf | `windsurf` | [Shared](#shared) |
| Gemini CLI | `gemini-cli` | [Shared](#shared) |
| VS Code | `vscode` | [VS Code](#vs-code) |
| Zed | `zed` | [Zed](#zed) |
| Cline | `cline` | [Cline](#cline) |
| Roo Code | `roo-code` | [Roo Code](#roo-code) |

These examples use the local `wdd` launcher. Merge the `win-dev-doctor`
entry into any existing server list to keep your other registrations.

### Shared

```json
{
  "mcpServers": {
    "win-dev-doctor": { "command": "wdd", "args": ["mcp"] }
  }
}
```

### VS Code

```json
{
  "servers": {
    "win-dev-doctor": { "type": "stdio", "command": "wdd", "args": ["mcp"] }
  }
}
```

### Zed

```json
{
  "context_servers": {
    "win-dev-doctor": { "command": "wdd", "args": ["mcp"] }
  }
}
```

### Cline

```json
{
  "mcpServers": {
    "win-dev-doctor": {
      "command": "wdd",
      "args": ["mcp"],
      "disabled": false,
      "autoApprove": []
    }
  }
}
```

### Roo Code

```json
{
  "mcpServers": {
    "win-dev-doctor": {
      "command": "wdd",
      "args": ["mcp"],
      "disabled": false,
      "alwaysAllow": []
    }
  }
}
```
