# win-dev-doctor (`wdd`)

> Fast, modular **CLI & MCP doctor** for Windows developers — audit `PATH`, kill stuck ports, inspect Windows dev config, reclaim gigabytes of cache space, and connect straight to **Claude Code / Cursor / Antigravity** via MCP.

[![CI](https://github.com/reillywalter/win-dev-doctor/actions/workflows/ci.yml/badge.svg?branch=main&event=push)](https://github.com/reillywalter/win-dev-doctor/actions/workflows/ci.yml)
[![PyPI version](https://img.shields.io/pypi/v/win-dev-doctor.svg)](https://pypi.org/project/win-dev-doctor/)
[![PyPI downloads](https://img.shields.io/pypi/dm/win-dev-doctor.svg)](https://pypi.org/project/win-dev-doctor/)
[![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-blue.svg)](https://www.python.org/downloads/)
[![MCP Ready](https://img.shields.io/badge/MCP-stdio%20server-38bdf8.svg)](#mcp-server-for-claude-code--cursor)
[![Official MCP Registry](https://img.shields.io/badge/Official%20MCP-Registry-3d6feb.svg)](https://registry.modelcontextprotocol.io/v0.1/servers?search=io.github.reillywalter%2Fwin-dev-doctor)
[![Glama MCP Server](https://img.shields.io/badge/Glama-MCP%20Server-6366f1.svg)](https://glama.ai/mcp/servers/reillywalter/win-dev-doctor)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)

![win-dev-doctor terminal demo](https://raw.githubusercontent.com/reillywalter/win-dev-doctor/main/assets/demo.svg)

## Why?

Developing on Windows comes with recurring friction:
- *"Port 3000 is already in use"* -> hunting PIDs with `netstat -ano | findstr` + Task Manager.
- Broken, duplicated, or shadowed `python.exe` / `node.exe` entries in `PATH`.
- `MAX_PATH` (260-char) crashes in `git`, `cargo`, `pip`, or `node_modules`.
- Symlink errors because Developer Mode is off.
- Slow builds because Windows Defender scans `repos/` and `.cargo/`.
- Gigabytes silently buried in `pip`, `uv`, `npm`, `pnpm`, `cargo`, and `gradle` caches.

**`wdd`** catches and fixes all of them from one tiny CLI — and exposes the same diagnostics as an **MCP server** so your AI coding agent can troubleshoot Windows for you.

## Install

```powershell
# With uv (recommended)
uv tool install win-dev-doctor

# Or run instantly without installing
uvx --from win-dev-doctor wdd check

# Or with pip
pip install win-dev-doctor

# Or with Scoop (installs the standalone wdd.exe)
scoop bucket add win-dev-doctor https://github.com/reillywalter/win-dev-doctor
scoop install win-dev-doctor/win-dev-doctor
```

The Scoop manifest lives in [`bucket/win-dev-doctor.json`](bucket/win-dev-doctor.json).
The release workflow updates it with the new version and SHA256 of
`wdd-windows-amd64.exe` after each `vX.Y.Z` release tag (pre-release tags are skipped).
Run `scoop update win-dev-doctor` to upgrade.

## Usage

### CLI quick reference

| Command | Useful flags | Example |
| --- | --- | --- |
| `check` | `--only` selects check IDs. `--strict` exits with code 1 on warnings or failures. | `wdd check --only path,git --strict` |
| `ports` | `--port` filters by port number. `--json` prints machine-readable results. | `wdd ports --port 3000 --json` |
| `fix` | `--dry-run` previews changes. `--no-git` skips Git fixes. | `wdd fix --dry-run --no-git` |
| `setup` | `--client` selects an MCP client. `--dry-run` previews changes. `--doctor` checks syntax and duplicate keys without editing files. | `wdd setup --doctor --json` |
| `config` | `--json` prints the current configuration in JSON. | `wdd config --json` |
| `report` | `--format` picks Markdown or HTML. `--output` selects the destination. | `wdd report --format html --output doctor.html` |

### List available checks
```powershell
wdd list             # Human-readable table
wdd list --json      # JSON array: id, category, name, tags, description
wdd list --category toolchain  # Only checks in one category (works with --json)
wdd list --count     # Only the number of checks (works with --category)
```

Listing shows registered check metadata without running the diagnostics.

### Run all health checks
```powershell
wdd check
wdd check --verbose
wdd check --only path,env,long-paths,git
wdd check --json
wdd check --strict      # Exit with code 1 on WARN or FAIL
wdd check --summary-only  # Only the final ok/info/warn/fail line
wdd check --category toolchain  # Restrict checks to one category
wdd check --parallel      # Run up to four checks at once in the same result order
wdd check --timeout 30    # Fail any check that runs longer than 30 seconds
wdd check --only pip-config,git --watch --interval 2  # Retry failures every two seconds
wdd check --plain       # ASCII status tags like [WARN] and borders without colors
wdd check --clipboard   # Copy the Markdown report to the clipboard
```

Use `--strict` (or its alias `--fail-on-warn`) in CI or pre-commit hooks when warnings should fail the check.
It also works with `--json`, which still prints the full report.

`wdd check --watch` runs the selected checks once, then retries only `FAIL` results (`WARN` too with
`--strict`). Each resolved check drops out of the retry loop. Set `--interval` to 0.2–3600 seconds
(default 5). Progress goes to stderr; stdout gets one final report for the full selection. The command
exits as soon as nothing is failing, or with code 130 if you press Ctrl+C. For continuous monitoring
of all selected checks, even healthy ones, use `wdd watch --only pip-config,git` instead.

`--timeout` accepts any positive number of seconds up to 3600 and can also be set once through the
`WDD_CHECK_TIMEOUT` environment variable; an explicit flag wins over the variable. Checks run without a
limit unless one of the two is set, so existing behaviour is unchanged.

`--clipboard` copies the same Markdown table that `--markdown` prints, then reports how many lines and
characters were copied. It uses `clip.exe` on Windows and `pbcopy`, `wl-copy`, `xclip`, or `xsel`
elsewhere, so paste straight into an issue or a chat without selecting terminal text. Add `--markdown`
to print the table as well. Only the Markdown report can be copied, so `--clipboard` cannot be combined
with `--json` or `--format sarif`.

### Project configuration

Run `wdd init` to create a `.wdd.toml` file, then set the checks and
ports the project uses. For example:

```toml
[wdd]
checks = ["tools", "ports", "path"]
ignore = ["defender"]
dev_ports = [3000, 5432, 8080]

[wdd.tool_versions]
node = "24"
python = "3.13"
```

`tool_versions` values match a full version or its dot-separated prefix.
When `.wdd.toml` is absent, the same settings can live under
`[tool.win-dev-doctor]` in `pyproject.toml`. In that case put versions in
`[tool.win-dev-doctor.tool_versions]`. `wdd check --only` overrides project
check selection. `wdd ports --all` and `--port` override the common port list.

See the [configuration reference](docs/CONFIGURATION.md) for all settings,
user defaults and precedence rules.

To validate saved reports in CI, run `wdd schema > wdd.schema.json` and pass
the file to a JSON Schema (Draft 2020-12) validator. The same schema accepts
both `wdd check --json` (including `--benchmark`) and `wdd path --json`
(including `--all`).

Use `wdd check --format` with `table` (default), `plain`, `json`, or `markdown`.
The shortcuts `--plain`, `--json`, and `--markdown` still work.

For SARIF 2.1.0 warnings and failures, run `wdd check --format sarif > wdd.sarif`.
For GitHub code scanning annotations, add `--sarif-location` with an existing
repository-relative file that owns the check, such as its checked-in workflow.

For CI test reports, run `wdd check --format junit > wdd-junit.xml`. Each check is
a JUnit test case: warnings are reported as skipped and failures as failures.

For a standalone, shareable HTML artifact, run `wdd check --format html > wdd-report.html`.
The report uses the same redaction and light/dark theme as `wdd report --format html`;
details can be expanded or collapsed without external dependencies. Add `--strict`
to return exit code 1 when any check warns or fails. Redaction covers recognized
usernames, hostnames and token patterns in the HTML; review a report before sharing.
With `--watch`, progress on stderr is not redacted: redirect stdout only, not `2>&1`.

Save a report before and after an environment change, then compare the two:

```powershell
wdd check --json > before.json
# Make the environment change, then run the same checks again.
wdd check --json > after.json
wdd diff before.json after.json
```

The table matches checks by ID and shows new warnings or failures, resolved
issues, and other status changes. A check missing from the second report is
shown as “Not in after”: it may simply have been excluded by `--only`.

### Check the developer environment before committing

Add the hook to your project's `.pre-commit-config.yaml`. Replace `<rev>` with
a tag or commit that includes the hook:

```yaml
repos:
  - repo: https://github.com/reillywalter/win-dev-doctor
    rev: <rev>
    hooks:
      - id: wdd-check
```

Run `pre-commit install` once in that project. The hook checks the local
environment on every commit and blocks the commit if a check warns or fails.
To limit it to checks your team relies on, add e.g. `args: [--only, git]` under
the hook ID. You can also run it on demand with `pre-commit run wdd-check --all-files`.

### Generate a shareable Markdown or HTML report (auto-redacts username)
```powershell
wdd report -o doctor-report.md
wdd report -o doctor-report.html
```

### Inspect & kill stuck ports
```powershell
wdd ports              # Common dev ports (3000, 5173, 8000, 8080, ...)
wdd ports --all        # Every listening TCP port
wdd ports --count      # Just the number of listening dev ports
wdd kill 3000          # Gracefully terminate whatever owns port 3000
wdd kill 3000 -f -y    # Force-kill without prompt
```

### Audit & fix your Windows `PATH` and Git config

For unstyled output, pass `--no-color` to `check`, `path`, `fix`, `ports`,
`clean`, or `init`, or set `NO_COLOR` to a nonempty value. In this mode,
`wdd ports --watch` prints a new snapshot per poll instead of redrawing the screen.

```powershell
wdd path               # Missing dirs, duplicates, shadowed binaries
wdd path --all         # Full resolution order
wdd path --export before.json  # Save the persisted system and user PATH on Windows (.json or .txt)
wdd path --diff before.json    # Show changes in PATH entries or their order since the snapshot
wdd path --fix         # Back up and remove missing/duplicate user PATH entries
wdd fix --dry-run      # Preview PATH & Git fixes before applying
wdd fix                # Apply fixes with automatic JSON backup
wdd fix --rollback     # Restore the previous PATH, Git & .wslconfig backup
wdd fix --list-backups # List saved PATH, Git & .wslconfig backups, newest first
wdd fix --restore backup-20261212T101500Z.json  # Restore a specific backup by name
```

`wdd fix --wslconfig` only touches `%USERPROFILE%\.wslconfig` (Windows-only). It previews and, after
confirmation and a backup, adds the [documented](https://learn.microsoft.com/en-us/windows/wsl/wsl-config)
keys that are missing: `[wsl2]` `memory` (half of RAM, capped at 8GB) and `swap` (a quarter of that, rounded
up to whole GB), plus `[experimental]` `autoMemoryReclaim=gradual` and `sparseVhd=true`. The 8GB cap and the
swap size are `wdd`'s own defaults, not WSL's (WSL's default swap is a quarter of the host RAM). Keys you
already set are kept and reported, and comments and other settings stay as they are. `--rollback` or
`--restore` puts the previous file back, or deletes it if `wdd` created it. Run `wsl --shutdown` afterwards to
apply the changes. `--wslconfig` can only be combined with `--dry-run` or `--yes`.

```powershell
wdd fix --wslconfig --dry-run  # Preview the .wslconfig additions
wdd fix --wslconfig            # Apply them with automatic JSON backup
```

### Reclaim developer cache space
```powershell
wdd clean --dry-run    # Preview pip, uv, npm, pnpm, yarn, cargo, ruff, gradle, nuget
wdd clean --json       # Report matching caches and their sizes in bytes without deleting anything
wdd clean              # Interactive cleanup
wdd clean -t pip,uv -y # Clean specific caches immediately
```

`--list-only` is an alias for `--dry-run`. JSON output is an array (empty if
no caches match). Each entry has `id`, `name`, `path`, and `size_bytes`.
With `--json --yes`, the command also cleans the selected caches and reports
`reclaimed_bytes` and `failed_items` per cache. An explicit dry run always takes precedence.

## GitHub Actions

Use the composite action on a Windows runner to check PATH, long path support,
and available disk space. Set `strict: "true"` to fail the step when a check
reports a warning or failure.

```yaml
jobs:
  environment:
    runs-on: windows-latest
    steps:
      - uses: actions/checkout@v4
      - uses: reillywalter/win-dev-doctor@main
        with:
          strict: "true"
```

## MCP Server (for Claude Code / Cursor)

[![win-dev-doctor MCP server](https://glama.ai/mcp/servers/reillywalter/win-dev-doctor/badge)](https://glama.ai/mcp/servers/reillywalter/win-dev-doctor)

Run `wdd mcp` to start a zero-dependency stdio MCP server exposing `run_health_check`, `inspect_path`, `list_ports`, `kill_port`, `scan_caches`, `clean_caches`, `preview_fixes`, `fix_environment`, `rollback_last_fix`, `generate_report`, and `setup_mcp_client`. You can also browse its tools and score on [Glama](https://glama.ai/mcp/servers/reillywalter/win-dev-doctor).

For clients that cannot launch a stdio process, `wdd mcp --transport http` serves the same tools as JSON-RPC over `POST /mcp`, with a `GET /health` probe. The HTTP listener binds to **loopback only** by default, and `--host` is opt-in:

```powershell
wdd mcp --transport http                 # http://127.0.0.1:8765/mcp (loopback only, default)
wdd mcp --transport http --port 9000     # same, on another port
wdd mcp --transport http --host 0.0.0.0  # every interface — prints a warning
```

`--host` defaults to `127.0.0.1`. Any non-loopback value prints a prominent warning, because each request can run local commands with your privileges; prefer keeping loopback and tunnelling over SSH when a remote agent needs access.
Auto-configure **Claude Desktop, Claude Code, Cursor, or VS Code** in one command (creates a `.bak` backup before editing), or inspect detected configs with `wdd config`:

```powershell
wdd config                                # Show detected AI clients & config paths
wdd setup --doctor                        # Check detected configs for syntax errors and duplicate keys
wdd setup --status                        # Inspect registrations without changing config files
wdd setup --dry-run                       # Preview config changes
wdd setup                                 # Register in detected clients
wdd setup --client claude-desktop,cursor  # Target specific clients
wdd ports --watch                         # Live-refresh listening dev ports
```

`wdd setup --doctor` reads detected configs without changing them. It exits with
code 1 if any config is invalid. Missing or unreadable files are skipped with
`INFO`. Add `--json` for machine-readable results.

`wdd setup --status` checks registrations for all supported clients, including
ones with no config file. It looks up launchers without starting any servers.
Use `--client cursor,vscode` with either command to narrow the list.

In clients with a prompt picker, choose `troubleshoot-port` to identify a port's owner, `fix-windows-path` to preview PATH repairs, or `clean-dev-disk` to review package caches before cleanup.

See the [MCP reference](docs/MCP.md) for tool permissions, resource URIs, prompts and client configuration examples.

### Supported MCP clients

| Client | Default config file (Windows) | Scope |
|---|---|---|
| Claude Desktop | `%APPDATA%\Claude\claude_desktop_config.json` | Global |
| Claude Code | `<project>\.mcp.json` | Per project |
| Cursor | `%USERPROFILE%\.cursor\mcp.json` | Global |
| VS Code | `<project>\.vscode\mcp.json` | Per project |
| Windsurf | `%USERPROFILE%\.codeium\windsurf\mcp_config.json` | Global |
| Zed | `%APPDATA%\Zed\settings.json` | Global |
| Cline for VS Code | `%APPDATA%\Code\User\globalStorage\saoudrizwan.claude-dev\settings\cline_mcp_settings.json` | Global |
| Roo Code for VS Code | `%APPDATA%\Code\User\globalStorage\rooveterinaryinc.roo-cline\settings\mcp_settings.json` | Global |
| Gemini CLI | `%USERPROFILE%\.gemini\settings.json` | Global |
| Continue | `%USERPROFILE%\.continue\mcpServers\mcp.json` | Global |

`wdd setup` writes the server entry to these files automatically (with a `.bak` backup first). VS Code uses the `servers` key instead of `mcpServers`.

Or add manually to your MCP config (`claude_desktop_config.json`, `.mcp.json`, or Cursor MCP settings):

```json
{
  "mcpServers": {
    "win-dev-doctor": {
      "command": "uvx",
      "args": ["--from", "win-dev-doctor", "wdd", "mcp"]
    }
  }
}
```

Or if `wdd` is already installed globally (`uv tool install win-dev-doctor`):

```json
{
  "mcpServers": {
    "win-dev-doctor": {
      "command": "wdd",
      "args": ["mcp"]
    }
  }
}
```

## Built-in Checks

The complete table is generated from the built-in check registry (including deep checks).
Regenerate with `uv run python scripts/generate_checks_table.py`.

<!-- BEGIN GENERATED CHECKS -->
| ID | Category | What it checks |
|---|---|---|
| `path` | environment | Detect missing folders, duplicate entries, and shadowed dev binaries in PATH. |
| `env` | environment | Check TEMP/TMP validity, global PYTHONHOME/PYTHONPATH leaks, and proxy variables. |
| `path-length` | environment | Warn before the persisted User PATH (2048 chars) or System PATH (4096 chars) reaches the Windows length limit. |
| `app-aliases` | path | Check whether the WindowsApps Python execution alias shadows the real python.exe on PATH. |
| `python-utf8` | environment | Check PYTHONUTF8 and PYTHONIOENCODING settings to prevent legacy code page issues on Windows. |
| `ssl-ca` | environment | Verify SSL_CERT_FILE, REQUESTS_CA_BUNDLE, NODE_EXTRA_CA_CERTS, and PIP_CERT paths. |
| `node-options` | environment | Verify NODE_OPTIONS --max-old-space-size is valid and does not exceed physical RAM. |
| `long-paths` | windows | Verify Win32 LongPathsEnabled registry setting (prevents MAX_PATH 260-char errors). |
| `encoding` | windows | Check the Windows console code page and Python UTF-8 mode. |
| `powershell-policy` | windows | Inspect the effective Windows PowerShell execution policy and user profile size. |
| `symlinks` | windows | Verify non-admin symlink creation (required by pnpm, uv, git, and monorepos). |
| `tools` | toolchain | Detect installed CLI tools (git, python, uv, node, rustc, go, docker, winget). |
| `rust` | toolchain | Check rustc/cargo availability, an MSVC rustup toolchain, ~/.cargo/bin on PATH, and the size of a shared Cargo target dir. |
| `cmake-ninja` | toolchain | Detect CMake and Ninja on PATH and report their versions. |
| `golang` | toolchain | Check Go version, GOPATH/GOMODCACHE/GOROOT, and whether GOPATH/bin is on PATH. |
| `node-managers` | toolchain | Detect nvm-windows, fnm and volta, and warn when several of them fight over node. |
| `bun` | toolchain | Check whether the Bun runtime is installed and ~/.bun/bin is on PATH. |
| `gh-cli` | toolchain | Check whether gh is installed and authenticated with GitHub. |
| `js-globals` | toolchain | Check whether npm, pnpm and Yarn Classic global executables are on Windows PATH. |
| `user-bin-links` | path | Scan user dev bin directories (~/.local/bin, ~/go/bin, CARGO_HOME/bin, APPDATA/npm) for broken symlinks or zero-byte shims. |
| `corepack` | toolchain | Check whether Node.js Corepack is on PATH and report its version. |
| `gh_copilot` | toolchain | Check whether `gh copilot --version` succeeds and report its version. |
| `java` | toolchain | Check JAVA_HOME validity and whether `java` on PATH matches it. |
| `cuda` | toolchain | Check the NVIDIA GPU driver, nvcc toolkit and CUDA_PATH. |
| `elixir` | toolchain | Detect Elixir and Mix on PATH and report their versions. |
| `clang` | toolchain | Detect Clang on PATH and report its version. |
| `dotnet` | toolchain | Report the selected .NET SDK, installed SDK count, and local NuGet configuration. |
| `gpu` | ai | Report Windows GPU models, drivers and CUDA, ROCm/HIP, DirectML and Vulkan runtime files. |
| `zig` | toolchain | Detect Zig compiler on PATH and report its version. |
| `git` | toolchain | Verify Git identity, core.longpaths, and line-ending (core.autocrlf) settings. |
| `git-defaults` | toolchain | Report the global init.defaultBranch and pull.rebase settings. |
| `git-signing` | toolchain | Check global Git signing settings, the signing executable, and the SSH signing key file. |
| `git-lfs` | toolchain | Check whether Git LFS is installed and its smudge filter is initialized. |
| `ssh` | toolchain | Check for default SSH keys in ~/.ssh, whether ssh-agent is reachable and, on Windows, whether the ssh-agent service is enabled and running. |
| `ssh-config` | toolchain | Check that ~/.ssh/config is readable, safe to use and has no obvious syntax errors. |
| `gitignore-global` | toolchain | Check whether Git's global excludes file is configured and exists. |
| `make` | toolchain | Check whether GNU Make is on PATH and report its version. |
| `fd` | toolchain | Check whether fd (fd-find) is on PATH and report its version. |
| `just` | toolchain | Check whether the just command runner is on PATH and report its version. |
| `meson` | toolchain | Check whether Meson is on PATH and report its version. |
| `pipx` | toolchain | Report the pipx version and whether its installed apps can be found on PATH. |
| `fzf` | toolchain | Check whether fzf (fuzzy finder) is on PATH and report its version. |
| `git-editor` | toolchain | Verify that global git config core.editor points to an installed editor on PATH or disk. |
| `pip-config` | toolchain | Check pip configuration files for malformed package index URLs. |
| `py-packaging` | toolchain | Detect poetry, pdm, hatch, twine, and ruff on PATH and check Poetry virtualenv settings. |
| `firewall` | runtime | Check for Windows Firewall rules blocking common local dev runtimes or ports. |
| `git-cred` | toolchain | Check that a global git credential.helper stores the passwords of remotes. |
| `power-plan` | windows | Read the active Windows power plan and warn when Power Saver may throttle builds. |
| `sqlite3` | toolchain | Check whether the sqlite3 command-line shell is on PATH and report its version. |
| `paging-file` | windows | Check whether the Windows paging file (virtual memory) is enabled and adequately sized. |
| `redis-cli` | toolchain | Check whether the redis-cli command-line client is on PATH and report its version. |
| `windows-terminal` | windows | Validate Windows Terminal settings.json and inspect the default profile's font. |
| `jq` | toolchain | Check whether the jq JSON processor is on PATH and report its version. |
| `python-launcher` | toolchain | Check the Windows Python launcher and detect a Store alias shadowing Python on PATH. |
| `media-cli` | toolchain | Check whether ffmpeg, ffprobe and magick are on PATH and report their versions. |
| `protobuf` | toolchain | Detect protoc, buf, and grpcurl on PATH and protoc copies with different versions. |
| `pyenv` | toolchain | Check whether pyenv-win is on PATH and report its version. |
| `ripgrep` | toolchain | Check whether ripgrep (rg) is on PATH and report its version. |
| `taskwarrior` | toolchain | Check whether Taskwarrior is on PATH and report its version. |
| `tldr` | toolchain | Check whether tldr is on PATH and report its version. |
| `wsl` | windows | Check whether WSL is available and list installed Linux distributions. |
| `bat` | toolchain | Check whether bat (cat with syntax highlighting) is on PATH and report its version. |
| `volta` | toolchain | Check whether Volta is on PATH and report its version. |
| `wslconfig` | windows | Check whether .wslconfig caps WSL2 memory and swap so Vmmem cannot take all host RAM. |
| `delta` | toolchain | Check whether delta (git-delta) is on PATH and report its version. |
| `eza` | toolchain | Check whether eza or its predecessor exa is on PATH. |
| `fnm` | toolchain | Check whether Fast Node Manager is on PATH and report its version. |
| `helm` | toolchain | Check whether Helm is on PATH and report its version. |
| `httpie` | toolchain | Check whether HTTPie is on PATH and report its version. |
| `kubectl` | toolchain | Check whether kubectl is on PATH and report its version. |
| `lazydocker` | toolchain | Check whether lazydocker is on PATH and report its version. |
| `lazygit` | toolchain | Check whether lazygit is on PATH and report its version. |
| `starship` | toolchain | Check whether Starship is on PATH and report its version. |
| `task-runner` | toolchain | Check whether the Taskfile runner is on PATH and report its version. |
| `uv` | toolchain | Check uv availability, version, and its global tool directory on PATH. |
| `zoxide` | toolchain | Check whether zoxide is on PATH and report its version. |
| `k9s` | toolchain | Check whether k9s is on PATH and report its version. |
| `mkcert` | toolchain | Check whether mkcert is on PATH and report its version. |
| `ngrok` | toolchain | Check whether ngrok is on PATH and report its version. |
| `act` | toolchain | Check whether act (local GitHub Actions runner) is on PATH and report its version. |
| `atuin` | toolchain | Check whether atuin (shell history sync) is on PATH and report its version. |
| `bazel` | toolchain | Check whether bazel or bazelisk is on PATH and report its version. |
| `caddy` | toolchain | Check whether Caddy is on PATH and report its version. |
| `chezmoi` | toolchain | Check whether chezmoi (dotfiles manager) is on PATH and report its version. |
| `dua` | toolchain | Check whether dua or ncdu (disk usage analyzer) is on PATH and report its version. |
| `fastfetch` | toolchain | Check whether fastfetch or neofetch is on PATH and report its version. |
| `fx_tool` | toolchain | Check whether fx (terminal JSON viewer) is on PATH and report its version. |
| `graphviz` | toolchain | Check whether Graphviz (`dot`) is on PATH and report its version. |
| `mongosh` | toolchain | Check whether mongosh (MongoDB Shell) is on PATH and report its version. |
| `nginx` | toolchain | Check whether nginx is on PATH and report its version. |
| `ninja` | toolchain | Check whether ninja (build tool) is on PATH and report its version. |
| `oha` | toolchain | Check whether oha (HTTP load tester) is on PATH and report its version. |
| `pandoc` | toolchain | Check whether pandoc (document converter) is on PATH and report its version. |
| `shellcheck` | toolchain | Check whether ShellCheck is on PATH and report its version. |
| `shfmt` | toolchain | Check whether shfmt (shell formatter) is on PATH and report its version. |
| `typst` | toolchain | Check whether typst (document compiler) is on PATH and report its version. |
| `yazi` | toolchain | Check whether yazi (terminal file manager) is on PATH and report its version. |
| `yq` | toolchain | Check whether yq (YAML processor) is on PATH and report its version. |
| `cloudflared` | toolchain | Check whether cloudflared is on PATH and report its version. |
| `sd` | toolchain | Check whether sd (find and replace) is on PATH and report its version. |
| `tilt` | toolchain | Check whether Tilt is on PATH and report its version. |
| `watchexec` | toolchain | Check whether watchexec is on PATH and report its version. |
| `hyperfine` | toolchain | Check whether hyperfine (benchmarking) is on PATH and report its version. |
| `pre-commit` | toolchain | Check whether pre-commit is on PATH and report its version. |
| `trivy` | toolchain | Check whether Trivy is on PATH and report its version. |
| `sops` | toolchain | Check whether sops is on PATH and report its version. |
| `tokei` | toolchain | Check whether tokei (code statistics) is on PATH and report its version. |
| `age` | toolchain | Check whether age is on PATH and report its version. |
| `xh` | toolchain | Check whether xh (HTTP client) is on PATH and report its version. |
| `btm` | toolchain | Check whether bottom (btm, system monitor) is on PATH and report its version. |
| `kind` | toolchain | Check whether kind (Kubernetes in Docker) is on PATH and report its version. |
| `kustomize` | toolchain | Check whether kustomize is on PATH and report its version. |
| `minikube` | toolchain | Check whether Minikube is on PATH and report its version. |
| `ports` | runtime | List processes bound to common local development ports (3000, 5173, 8000, 8080, etc.). |
| `tesseract` | toolchain | Check whether Tesseract OCR is on PATH and report its version. |
| `bandwhich` | toolchain | Check whether bandwhich (terminal bandwidth monitor) is on PATH and report its version. |
| `excluded-ports` | runtime | Detect Hyper-V / WSL2 / WinNAT reserved TCP port ranges blocking common dev ports. |
| `procs` | toolchain | Check whether procs (ps replacement) is on PATH and report its version. |
| `direnv-hook` | toolchain | Check whether direnv is on PATH and report its version. |
| `hosts-file` | runtime | Verify localhost resolution and check the hosts file for duplicate, malformed or suspicious entries. |
| `loopback` | runtime | Bind, connect and exchange bytes over 127.0.0.1 to confirm local TCP loopback works. |
| `mise` | toolchain | Check whether mise (development tool manager) is on PATH and report its version. |
| `biome` | toolchain | Check whether Biome is on PATH and report its version. |
| `mypy` | toolchain | Check whether mypy is on PATH and report its version. |
| `pyright` | toolchain | Check whether Pyright is on PATH and report its version. |
| `ruff` | toolchain | Check whether Ruff is on PATH and report its version. |
| `ansible` | toolchain | Check whether ansible is on PATH and report its version. |
| `dust` | toolchain | Check whether dust is on PATH and report its version. |
| `kotlin` | toolchain | Check whether kotlinc is on PATH and report its version. |
| `mosh` | toolchain | Check whether mosh (mobile shell) is on PATH and report its version. |
| `scala` | toolchain | Check whether scala or sbt is on PATH. |
| `terraform` | toolchain | Check whether terraform or tofu is on PATH and report their versions. |
| `oxlint` | toolchain | Check whether oxlint is on PATH and report its version. |
| `choco` | toolchain | Check whether the Chocolatey package manager (choco) is on PATH and report its version. |
| `caches` | disk | Measure reclaimable space in pip, uv, npm, pnpm, cargo, gradle, and ruff caches. |
| `disk-space` | disk | Check free space on the system drive and the current workspace drive. |
| `gomodcache` | disk | Report the location and size of the Go module cache. |
| `temp-dir` | disk | Verify TEMP and TMP point to existing writable directories with sufficient free space. |
| `cache-space` | disk | Warn when winget, Scoop, or uv cache folders have less than 2 GB of free disk space. |
| `workspace-deps` | disk | Detect bloated node_modules, .venv, target, and build directories in the current workspace. |
| `linux-limits` | performance | Check inotify max_user_watches and the open-file limit on Linux/WSL. |
| `defender` | performance | Check whether dev folders have Windows Defender exclusions. |
| `poetry` | toolchain | Report the Poetry version and size of its configured cache and virtualenv directories. |
| `glow` | toolchain | Check for Glow, the terminal Markdown reader. |
| `jvm-build` | toolchain | Report the versions of Maven and Gradle found on PATH. |
| `deno` | toolchain | Check the Deno runtime version and its global command directory on PATH. |
| `php-env` | toolchain | Report the PHP CLI and optional Composer versions on PATH. |
| `postgres` | toolchain | Check whether psql is on PATH and report the installed client version. |
| `cloud-cli` | toolchain | Check which of aws, az and gcloud are on PATH and report their versions. |
| `ruby-env` | toolchain | Report the Ruby, RubyGems, and Bundler versions on PATH. |
| `aws_cli` | toolchain | Check the AWS CLI version and whether AWS_PROFILE or a local config file is present. |
| `scoop` | toolchain | Check that Scoop's shims directory is on PATH and that its shims point to existing apps. |
| `vhdx-bloat` | disk | Detect oversized Docker Desktop and WSL2 .vhdx virtual disks. |
| `winget` | toolchain | Report WinGet health and available upgrades for common developer packages. |
| `onedrive` | performance | Check whether the current directory, Desktop, or Documents is inside OneDrive. |
| `pending-reboot` | windows | Inspect registry indicators that a Windows reboot may be needed before installing tools. |
| `cpp-tools` | toolchain | Report CMake, Ninja, Clang, and compiler cache tools and check for a CMake build backend. |
| `ide-cli` | toolchain | Check editor launchers on PATH and common Windows installations missing a launcher. |
| `docker` | toolchain | Check whether Docker is on PATH and its configured engine responds. |
| `conda` | toolchain | Detect Conda-family tools and warn when an active environment may override a project interpreter. |
| `podman` | toolchain | Check whether Podman is on PATH and its Podman machine is running. |
| `torch-cuda` | toolchain | Compare the CUDA runtime a PyTorch wheel was built for with the driver's CUDA ceiling. |
| `browser-caches` | performance | Measure downloaded browser binaries in Playwright and Puppeteer caches. |
| `temp-bloat` | performance | Check the disk usage of files in Windows TEMP that are at least 30 days old. |
| `dotfiles-secrets` | security | Audit .npmrc, .pypirc, and .netrc for plaintext tokens or passwords. |
| `msvc` | toolchain | Check for the MSVC compiler, its matching linker, and Visual Studio C++ installations. |
| `homebrew` | toolchain | Check the installed Homebrew prefix and its bin directory on PATH. |
| `repo-hygiene` | security | Warn when .env or .env.local in the current Git repository is tracked by Git. |
| `env-secrets` | security | Detect plaintext API keys, tokens, and passwords in tracked .env files and shell profiles. |
| `xcode-clt` | toolchain | Check that macOS has an existing developer directory selected by xcode-select. |
| `java-android` | toolchain | Check JAVA_HOME, Android SDK locations, and Java and ADB PATH precedence. |
| `clock-sync` | windows | Check whether Windows Time is disabled or reports a significant phase offset. |
| `aider` | ai | Check whether aider is on PATH and report its version. |
| `claude` | ai | Check the Claude Code CLI version and validate user settings.json syntax. |
| `codex` | ai | Check the Codex CLI version and validate the user config.toml syntax. |
| `cursor` | ai | Check whether the cursor CLI is on PATH and report its version. |
| `gemini` | ai | Check the Gemini CLI version and validate user settings.json syntax. |
| `huggingface` | ai | Look for hf or huggingface-cli on PATH and measure the default Hugging Face cache. |
| `lm_studio` | ai | Check whether the LM Studio CLI (lms) is on PATH and its local server port (1234) is listening. |
| `local_llm` | ai | Check whether llama-server, vLLM or Jan is on PATH or answering on its default port, and warn when another program holds the port of an installed one. |
| `mcp-servers` | ai | Check that the command of each MCP server in Claude, Cursor, VS Code, Gemini CLI, Continue and other client configs exists. Never starts a server or shows its arguments. |
| `ollama` | ai | Check whether Ollama CLI is on PATH and its local API port (11434) is listening. |
| `opencode-goose` | ai | Check whether opencode or goose AI coding CLI is on PATH and report its version. |
| `playwright` | toolchain | Check whether Playwright is installed and browser binaries exist in the Playwright cache. |
| `starship-config` | toolchain | Validate the TOML syntax of the Starship prompt configuration. |
| `virtualization` | windows | Inspect the Windows hypervisor and CPU firmware virtualization flags. |
| `python-env` | toolchain | Check active Python environments, the project .venv, and pip install defaults. |
| `recent-crashes` | windows | Count development-tool application crashes in the Windows event log over the last 24 hours. |
| `local-dbs` | toolchain | Check for local database clients and listeners on their common TCP ports. |
| `dev-drive` | windows | Check local ReFS volumes for Windows Dev Drive configuration. |
<!-- END GENERATED CHECKS -->

## Troubleshooting / FAQ

Short answers to the most common first-run problems. For anything else,
`wdd check` already reports it — run `wdd check --only <id>` (see Built-in
Checks above) to narrow it down.

**`uvx` is not found in PowerShell**

Install `uv`, then reopen the terminal so the new `PATH` takes effect:

```powershell
irm https://astral.sh/uv/install.ps1 | iex
uvx --version
```

Verify with `wdd check --only tools` — it reports the `uv` version it finds
on `PATH`.

**PowerShell blocks scripts (`ExecutionPolicy`)**

```powershell
Get-ExecutionPolicy -List
Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser
```

`CurrentUser` scope needs no admin rights and only allows scripts you
downloaded, not ones you wrote. Reopen the terminal and retry.

**Colors look broken (`TERM` / no-color output)**

If the table renders with raw escape codes or unreadable colors, force plain
output for that run:

```powershell
wdd check --no-color   # plain text, no ANSI colors
wdd check --plain      # [WARN]-style ASCII tags, no styling
```

`wdd check` automatically uses the same ASCII output when stdout uses a non-UTF-8
encoding, such as cp866 or cp1251 in legacy CMD and Windows PowerShell 5.1.

Both flags also work with `wdd path` and `--json`. In VS Code's terminal,
making sure `TERM` is set (e.g. `xterm-256color`) helps too.

**`MAX_PATH` / long-path crashes (`LongPathsEnabled`)**

`wdd check --only long-paths` tells you whether the Win32 registry flag is
set. If it is disabled, run once in an **Admin** PowerShell, then restart your
terminal:

```powershell
Set-ItemProperty -Path "HKLM:\SYSTEM\CurrentControlSet\Control\FileSystem" -Name "LongPathsEnabled" -Value 1
```

**`uvx` is running a stale copy of `win-dev-doctor`**

`uvx` caches the ephemeral environment. Force a fresh download:

```powershell
uvx --no-cache --from win-dev-doctor wdd check
```

If you installed with `uv tool install win-dev-doctor`, update it with
`uv tool upgrade win-dev-doctor` instead.

**Windows Defender reports missing exclusions or an unreadable list**

Run `wdd check --only defender --verbose` to see the development folders it
checked. If the list is unreadable, check whether Microsoft Defender is the
active antivirus. Reading its exclusions can require an administrator terminal.
On managed devices, ask your security administrator about any performance issue
and the applicable policy for development folders.

### Shell completion

Generate completion for the terminal you use. The `completion` command prints
the script so you can load it from that shell's profile.

In Windows PowerShell 5.1 or PowerShell 7, generate a UTF-8 script:

```powershell
$completionFile = Join-Path $env:LOCALAPPDATA 'wdd-completion.ps1'
wdd completion powershell | Set-Content -LiteralPath $completionFile -Encoding utf8
. $completionFile
```

To load it on future starts, add
`. (Join-Path $env:LOCALAPPDATA 'wdd-completion.ps1')` to
`$PROFILE.CurrentUserCurrentHost` in each PowerShell version you use.

In Git Bash, save and source its Bash completion script:

```bash
mkdir -p ~/.config/wdd
wdd completion bash > ~/.config/wdd/completion.bash
source ~/.config/wdd/completion.bash
```

Add the `source` line to `~/.bashrc` for future Git Bash sessions.

In Zsh, run `wdd completion zsh --install` and open a new shell. If you
export `ZDOTDIR`, use an absolute path. The installer uses `$ZDOTDIR/.zshrc`
or `~/.zshrc` and initializes completion only if `compdef` isn't available.
To set it up manually instead:

```zsh
mkdir -p "${ZDOTDIR:-$HOME}/.config/wdd"
wdd completion zsh > "${ZDOTDIR:-$HOME}/.config/wdd/completion.zsh"
(( $+functions[compdef] )) || { autoload -Uz compinit && compinit; } && source "${ZDOTDIR:-$HOME}/.config/wdd/completion.zsh"
```

Add the last line to `.zshrc` for future Zsh sessions.

For any of these shells, `wdd completion <shell> --install` shows the script
path and the line it will append to the profile, then asks for confirmation
(`--yes` skips the prompt). It backs up an existing profile to `<profile>.bak`.
If the line is already there, it only refreshes the script, without prompting.

## FAQ

### Do I need administrator privileges to run `wdd`?

No. `wdd check`, `wdd clean`, `wdd report`, and default `wdd fix` (user PATH cleanup, Git config, and `.wslconfig`) run without administrator rights. Only machine-wide fixes (`wdd fix --long-paths` and `wdd fix --defender`) require an elevated terminal — without elevation, `wdd` makes no changes and prints the exact PowerShell command to copy and run as Administrator.

### Should I run `wdd` on native Windows or inside WSL2?

Run `wdd` on native Windows (PowerShell, Command Prompt, or Git Bash) to diagnose Windows PATH, registry, Defender exclusions, ports, and `.wslconfig` settings. You can also run `wdd check` inside WSL2 or Linux/macOS to inspect cross-platform toolchains (Python, Node, Rust, Go, Git, Docker, etc.); Windows-only checks automatically report as informational/skipped on non-Windows platforms.

### Does `wdd` work offline?

Yes. All diagnostic checks, `wdd fix`, `wdd clean`, and `wdd report` inspect only local files, environment variables, registry keys, and installed CLI binaries — no telemetry is collected and no internet access is required once `win-dev-doctor` is installed.

## Contributing Quickstart

```powershell
git clone https://github.com/reillywalter/win-dev-doctor.git
cd win-dev-doctor
uv sync --extra dev
uv run pytest -q
```

## Contributing (1 File = 1 Check)

Want to add a check for MSVC Build Tools, Docker/WSL2 memory limits, OpenSSH Agent, Scoop, or VS Code?

Drop a single file in `src/win_dev_doctor/checks/` subclassing `BaseCheck` — the registry discovers it automatically. Browse ready-to-pick tasks on the [Contribute page](https://github.com/reillywalter/win-dev-doctor/contribute) or open [`good first issue`](https://github.com/reillywalter/win-dev-doctor/issues?q=is%3Aissue+is%3Aopen+label%3A%22good+first+issue%22) tickets, and read [CONTRIBUTING.md](CONTRIBUTING.md).

## License

[MIT](LICENSE)

<!-- mcp-name: io.github.reillywalter/win-dev-doctor -->

### Project Config (`wdd init`) & Interactive Fixes

```powershell
wdd init                  # Generate .wdd.toml with auto-detected project checks
wdd fix --interactive     # Step-by-step confirmation for PATH and Git fixes
```

### Elevation-aware fixes (`--long-paths`, `--defender`)

```powershell
wdd fix --long-paths --dry-run   # Preview LongPathsEnabled=1 and the exact elevated PowerShell command
wdd fix --long-paths --yes       # Apply it (needs an elevated terminal)
wdd fix --defender --dry-run     # Copy-paste Add-MpPreference commands for unexcluded dev folders
wdd fix --defender --yes         # Add the exclusions (needs an elevated terminal)
```

Without administrator rights, `wdd` never changes anything: it prints the exact command to paste into an elevated PowerShell.

### Health Score, `wdd wrapped` & New Year 2027

```powershell
wdd wrapped                      # Shareable summary card: score, AI tools, cache size, top 3 quick wins
wdd wrapped --json               # Machine-readable wrapped summary
wdd check --min-score 80         # Fail with exit code 1 when Health Score drops below 80
wdd check --new-year             # Optional festive New Year 2027 banner (Rich table mode only)
wdd report --bundle diag.zip     # Redacted diagnostic zip (HTML, MD, checks.json, path.json, system.json)
```

> **Happy New Year 2027!** Huge thank you to all **60 contributors** who pushed 275+ commits, 250+ merged PRs, and built **188+ checks** in December 2026.

If `win-dev-doctor` saved you time, a ⭐ on GitHub helps other Windows developers discover it.
