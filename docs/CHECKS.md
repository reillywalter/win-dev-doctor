# Built-in checks reference

This reference is generated from the built-in check registry. It includes checks marked as deep; it does not run checks or inspect your machine.

Regenerate it after changing check metadata with `uv run python scripts/generate_checks_reference.py`.

## Find and run a check

Use `wdd list` to browse available checks. To diagnose one check and see its details and current fix hint, run `wdd check --only <id> --verbose`, for example `wdd check --only sqlite3 --verbose`.

The descriptions below come from each check's registry metadata. A check's suggested fix can depend on the machine and the exact finding, so use the `details` and `fix_hint` shown by the targeted run rather than applying a generic change.

## Status meanings

| Status | Meaning | Typical next step |
| --- | --- | --- |
| `OK` | The check found the condition it considers healthy. | No change is usually needed. |
| `INFO` | Informational result, often an optional tool or platform-specific check being skipped. | Read the message; install or configure an optional tool only if you need it. |
| `WARN` | A possible issue or degraded configuration was found. | Review `details` and apply the displayed `fix_hint` if it fits your setup. |
| `FAIL` | A required check could not run or found a condition needing attention. | Use the displayed `fix_hint`, then rerun the targeted check. |

`wdd check --strict` also treats warnings as a failing result. Check-specific fix hints are emitted by the check at runtime because they can depend on the current finding.

## Ai

| ID | Check | What it inspects |
| --- | --- | --- |
| `gpu` | GPU and local AI runtimes | Report Windows GPU models, drivers and CUDA, ROCm/HIP, DirectML and Vulkan runtime files. |
| `aider` | Aider CLI | Check whether aider is on PATH and report its version. |
| `claude` | Claude Code | Check the Claude Code CLI version and validate user settings.json syntax. |
| `codex` | OpenAI Codex CLI | Check the Codex CLI version and validate the user config.toml syntax. |
| `cursor` | Cursor CLI | Check whether the cursor CLI is on PATH and report its version. |
| `gemini` | Gemini CLI | Check the Gemini CLI version and validate user settings.json syntax. |
| `huggingface` | Hugging Face CLI | Look for hf or huggingface-cli on PATH and measure the default Hugging Face cache. |
| `lm_studio` | LM Studio Local AI | Check whether the LM Studio CLI (lms) is on PATH and its local server port (1234) is listening. |
| `local_llm` | Local LLM servers | Check whether llama-server, vLLM or Jan is on PATH or answering on its default port, and warn when another program holds the port of an installed one. |
| `mcp-servers` | MCP server commands | Check that the command of each MCP server in Claude, Cursor, VS Code, Gemini CLI, Continue and other client configs exists. Never starts a server or shows its arguments. |
| `ollama` | Ollama Local AI | Check whether Ollama CLI is on PATH and its local API port (11434) is listening. |
| `opencode-goose` | OpenCode / Goose CLI | Check whether opencode or goose AI coding CLI is on PATH and report its version. |

## Disk

| ID | Check | What it inspects |
| --- | --- | --- |
| `caches` | Developer Caches | Measure reclaimable space in pip, uv, npm, pnpm, cargo, gradle, and ruff caches. |
| `disk-space` | Free Disk Space | Check free space on the system drive and the current workspace drive. |
| `gomodcache` | Go Module Cache | Report the location and size of the Go module cache. |
| `temp-dir` | TEMP / TMP Directories | Verify TEMP and TMP point to existing writable directories with sufficient free space. |
| `cache-space` | Package Cache Free Space | Warn when winget, Scoop, or uv cache folders have less than 2 GB of free disk space. |
| `workspace-deps` | Workspace Dependencies Bloat | Detect bloated node_modules, .venv, target, and build directories in the current workspace. |
| `vhdx-bloat` | Docker & WSL2 VHDX Size | Detect oversized Docker Desktop and WSL2 .vhdx virtual disks. |

## Environment

| ID | Check | What it inspects |
| --- | --- | --- |
| `path` | PATH Health | Detect missing folders, duplicate entries, and shadowed dev binaries in PATH. |
| `env` | Dev Env Variables | Check TEMP/TMP validity, global PYTHONHOME/PYTHONPATH leaks, and proxy variables. |
| `path-length` | PATH Length | Warn before the persisted User PATH (2048 chars) or System PATH (4096 chars) reaches the Windows length limit. |
| `python-utf8` | Python UTF-8 Env Settings | Check PYTHONUTF8 and PYTHONIOENCODING settings to prevent legacy code page issues on Windows. |
| `ssl-ca` | Custom SSL CA Bundles | Verify SSL_CERT_FILE, REQUESTS_CA_BUNDLE, NODE_EXTRA_CA_CERTS, and PIP_CERT paths. |
| `node-options` | Node.js NODE_OPTIONS Memory Limit | Verify NODE_OPTIONS --max-old-space-size is valid and does not exceed physical RAM. |

## Path

| ID | Check | What it inspects |
| --- | --- | --- |
| `app-aliases` | Windows App Execution Aliases | Check whether the WindowsApps Python execution alias shadows the real python.exe on PATH. |
| `user-bin-links` | User Dev Bin Links & Shims | Scan user dev bin directories (~/.local/bin, ~/go/bin, CARGO_HOME/bin, APPDATA/npm) for broken symlinks or zero-byte shims. |

## Performance

| ID | Check | What it inspects |
| --- | --- | --- |
| `linux-limits` | Linux Watcher Limits | Check inotify max_user_watches and the open-file limit on Linux/WSL. |
| `defender` | Defender Exclusions | Check whether dev folders have Windows Defender exclusions. |
| `onedrive` | OneDrive workspace location | Check whether the current directory, Desktop, or Documents is inside OneDrive. |
| `browser-caches` | Browser automation caches | Measure downloaded browser binaries in Playwright and Puppeteer caches. |
| `temp-bloat` | Stale temporary files | Check the disk usage of files in Windows TEMP that are at least 30 days old. |

## Runtime

| ID | Check | What it inspects |
| --- | --- | --- |
| `firewall` | Windows Firewall Dev Rules | Check for Windows Firewall rules blocking common local dev runtimes or ports. |
| `ports` | Active Dev Ports | List processes bound to common local development ports (3000, 5173, 8000, 8080, etc.). |
| `excluded-ports` | Excluded TCP Port Ranges | Detect Hyper-V / WSL2 / WinNAT reserved TCP port ranges blocking common dev ports. |
| `hosts-file` | Hosts File & Localhost | Verify localhost resolution and check the hosts file for duplicate, malformed or suspicious entries. |
| `loopback` | Loopback Sockets | Bind, connect and exchange bytes over 127.0.0.1 to confirm local TCP loopback works. |

## Security

| ID | Check | What it inspects |
| --- | --- | --- |
| `dotfiles-secrets` | Dotfiles Secret Audit | Audit .npmrc, .pypirc, and .netrc for plaintext tokens or passwords. |
| `repo-hygiene` | Repo .env Hygiene | Warn when .env or .env.local in the current Git repository is tracked by Git. |
| `env-secrets` | Environment Secrets | Detect plaintext API keys, tokens, and passwords in tracked .env files and shell profiles. |

## Toolchain

| ID | Check | What it inspects |
| --- | --- | --- |
| `tools` | Developer Toolchain | Detect installed CLI tools (git, python, uv, node, rustc, go, docker, winget). |
| `rust` | Rust Toolchain | Check rustc/cargo availability, an MSVC rustup toolchain, ~/.cargo/bin on PATH, and the size of a shared Cargo target dir. |
| `cmake-ninja` | CMake and Ninja | Detect CMake and Ninja on PATH and report their versions. |
| `golang` | Go Toolchain | Check Go version, GOPATH/GOMODCACHE/GOROOT, and whether GOPATH/bin is on PATH. |
| `node-managers` | Node Version Managers | Detect nvm-windows, fnm and volta, and warn when several of them fight over node. |
| `bun` | Bun | Check whether the Bun runtime is installed and ~/.bun/bin is on PATH. |
| `gh-cli` | GitHub CLI | Check whether gh is installed and authenticated with GitHub. |
| `js-globals` | JS Global Executables | Check whether npm, pnpm and Yarn Classic global executables are on Windows PATH. |
| `corepack` | Corepack | Check whether Node.js Corepack is on PATH and report its version. |
| `gh_copilot` | GitHub Copilot CLI | Check whether `gh copilot --version` succeeds and report its version. |
| `java` | Java (JAVA_HOME) | Check JAVA_HOME validity and whether `java` on PATH matches it. |
| `cuda` | CUDA / NVIDIA GPU | Check the NVIDIA GPU driver, nvcc toolkit and CUDA_PATH. |
| `elixir` | Elixir & Mix | Detect Elixir and Mix on PATH and report their versions. |
| `clang` | Clang | Detect Clang on PATH and report its version. |
| `dotnet` | .NET SDK | Report the selected .NET SDK, installed SDK count, and local NuGet configuration. |
| `zig` | Zig | Detect Zig compiler on PATH and report its version. |
| `git` | Git Windows Config | Verify Git identity, core.longpaths, and line-ending (core.autocrlf) settings. |
| `git-defaults` | Git Branch and Pull Defaults | Report the global init.defaultBranch and pull.rebase settings. |
| `git-signing` | Git Commit Signing | Check global Git signing settings, the signing executable, and the SSH signing key file. |
| `git-lfs` | Git LFS | Check whether Git LFS is installed and its smudge filter is initialized. |
| `ssh` | SSH Keys & Agent | Check for default SSH keys in ~/.ssh, whether ssh-agent is reachable and, on Windows, whether the ssh-agent service is enabled and running. |
| `ssh-config` | SSH Client Config | Check that ~/.ssh/config is readable, safe to use and has no obvious syntax errors. |
| `gitignore-global` | Global Git Ignore | Check whether Git's global excludes file is configured and exists. |
| `make` | Make | Check whether GNU Make is on PATH and report its version. |
| `fd` | fd | Check whether fd (fd-find) is on PATH and report its version. |
| `just` | just | Check whether the just command runner is on PATH and report its version. |
| `meson` | Meson | Check whether Meson is on PATH and report its version. |
| `pipx` | pipx | Report the pipx version and whether its installed apps can be found on PATH. |
| `fzf` | fzf | Check whether fzf (fuzzy finder) is on PATH and report its version. |
| `git-editor` | Git Core Editor | Verify that global git config core.editor points to an installed editor on PATH or disk. |
| `pip-config` | pip Configuration | Check pip configuration files for malformed package index URLs. |
| `py-packaging` | Python Packaging Tools | Detect poetry, pdm, hatch, twine, and ruff on PATH and check Poetry virtualenv settings. |
| `git-cred` | Git Credential Helper | Check that a global git credential.helper stores the passwords of remotes. |
| `sqlite3` | SQLite CLI | Check whether the sqlite3 command-line shell is on PATH and report its version. |
| `redis-cli` | Redis CLI | Check whether the redis-cli command-line client is on PATH and report its version. |
| `jq` | jq | Check whether the jq JSON processor is on PATH and report its version. |
| `python-launcher` | Python Launcher | Check the Windows Python launcher and detect a Store alias shadowing Python on PATH. |
| `media-cli` | media-cli | Check whether ffmpeg, ffprobe and magick are on PATH and report their versions. |
| `protobuf` | Protobuf / gRPC | Detect protoc, buf, and grpcurl on PATH and protoc copies with different versions. |
| `pyenv` | pyenv | Check whether pyenv-win is on PATH and report its version. |
| `ripgrep` | ripgrep | Check whether ripgrep (rg) is on PATH and report its version. |
| `taskwarrior` | Taskwarrior | Check whether Taskwarrior is on PATH and report its version. |
| `tldr` | tldr | Check whether tldr is on PATH and report its version. |
| `bat` | bat | Check whether bat (cat with syntax highlighting) is on PATH and report its version. |
| `volta` | Volta | Check whether Volta is on PATH and report its version. |
| `delta` | delta | Check whether delta (git-delta) is on PATH and report its version. |
| `eza` | eza / exa | Check whether eza or its predecessor exa is on PATH. |
| `fnm` | Fast Node Manager | Check whether Fast Node Manager is on PATH and report its version. |
| `helm` | Helm | Check whether Helm is on PATH and report its version. |
| `httpie` | HTTPie | Check whether HTTPie is on PATH and report its version. |
| `kubectl` | kubectl | Check whether kubectl is on PATH and report its version. |
| `lazydocker` | lazydocker | Check whether lazydocker is on PATH and report its version. |
| `lazygit` | lazygit | Check whether lazygit is on PATH and report its version. |
| `starship` | Starship | Check whether Starship is on PATH and report its version. |
| `task-runner` | Task (Taskfile) | Check whether the Taskfile runner is on PATH and report its version. |
| `uv` | uv | Check uv availability, version, and its global tool directory on PATH. |
| `zoxide` | zoxide | Check whether zoxide is on PATH and report its version. |
| `k9s` | k9s | Check whether k9s is on PATH and report its version. |
| `mkcert` | mkcert | Check whether mkcert is on PATH and report its version. |
| `ngrok` | ngrok | Check whether ngrok is on PATH and report its version. |
| `act` | act | Check whether act (local GitHub Actions runner) is on PATH and report its version. |
| `atuin` | Atuin | Check whether atuin (shell history sync) is on PATH and report its version. |
| `bazel` | Bazel | Check whether bazel or bazelisk is on PATH and report its version. |
| `caddy` | Caddy | Check whether Caddy is on PATH and report its version. |
| `chezmoi` | chezmoi | Check whether chezmoi (dotfiles manager) is on PATH and report its version. |
| `dua` | dua | Check whether dua or ncdu (disk usage analyzer) is on PATH and report its version. |
| `fastfetch` | Fastfetch | Check whether fastfetch or neofetch is on PATH and report its version. |
| `fx_tool` | fx | Check whether fx (terminal JSON viewer) is on PATH and report its version. |
| `graphviz` | Graphviz | Check whether Graphviz (`dot`) is on PATH and report its version. |
| `mongosh` | MongoDB Shell | Check whether mongosh (MongoDB Shell) is on PATH and report its version. |
| `nginx` | nginx | Check whether nginx is on PATH and report its version. |
| `ninja` | Ninja | Check whether ninja (build tool) is on PATH and report its version. |
| `oha` | oha | Check whether oha (HTTP load tester) is on PATH and report its version. |
| `pandoc` | pandoc | Check whether pandoc (document converter) is on PATH and report its version. |
| `shellcheck` | ShellCheck | Check whether ShellCheck is on PATH and report its version. |
| `shfmt` | shfmt | Check whether shfmt (shell formatter) is on PATH and report its version. |
| `typst` | Typst | Check whether typst (document compiler) is on PATH and report its version. |
| `yazi` | Yazi | Check whether yazi (terminal file manager) is on PATH and report its version. |
| `yq` | yq | Check whether yq (YAML processor) is on PATH and report its version. |
| `cloudflared` | cloudflared | Check whether cloudflared is on PATH and report its version. |
| `sd` | sd | Check whether sd (find and replace) is on PATH and report its version. |
| `tilt` | tilt | Check whether Tilt is on PATH and report its version. |
| `watchexec` | watchexec | Check whether watchexec is on PATH and report its version. |
| `hyperfine` | hyperfine | Check whether hyperfine (benchmarking) is on PATH and report its version. |
| `pre-commit` | pre-commit | Check whether pre-commit is on PATH and report its version. |
| `trivy` | trivy | Check whether Trivy is on PATH and report its version. |
| `sops` | sops | Check whether sops is on PATH and report its version. |
| `tokei` | tokei | Check whether tokei (code statistics) is on PATH and report its version. |
| `age` | age | Check whether age is on PATH and report its version. |
| `xh` | xh | Check whether xh (HTTP client) is on PATH and report its version. |
| `btm` | btm | Check whether bottom (btm, system monitor) is on PATH and report its version. |
| `kind` | kind | Check whether kind (Kubernetes in Docker) is on PATH and report its version. |
| `kustomize` | kustomize | Check whether kustomize is on PATH and report its version. |
| `minikube` | Minikube | Check whether Minikube is on PATH and report its version. |
| `tesseract` | Tesseract OCR | Check whether Tesseract OCR is on PATH and report its version. |
| `bandwhich` | bandwhich | Check whether bandwhich (terminal bandwidth monitor) is on PATH and report its version. |
| `procs` | procs | Check whether procs (ps replacement) is on PATH and report its version. |
| `direnv-hook` | direnv | Check whether direnv is on PATH and report its version. |
| `mise` | mise | Check whether mise (development tool manager) is on PATH and report its version. |
| `biome` | Biome | Check whether Biome is on PATH and report its version. |
| `mypy` | mypy | Check whether mypy is on PATH and report its version. |
| `pyright` | Pyright | Check whether Pyright is on PATH and report its version. |
| `ruff` | Ruff | Check whether Ruff is on PATH and report its version. |
| `ansible` | Ansible | Check whether ansible is on PATH and report its version. |
| `dust` | dust | Check whether dust is on PATH and report its version. |
| `kotlin` | Kotlin | Check whether kotlinc is on PATH and report its version. |
| `mosh` | mosh | Check whether mosh (mobile shell) is on PATH and report its version. |
| `scala` | Scala / sbt | Check whether scala or sbt is on PATH. |
| `terraform` | Terraform / OpenTofu | Check whether terraform or tofu is on PATH and report their versions. |
| `oxlint` | oxlint | Check whether oxlint is on PATH and report its version. |
| `choco` | Chocolatey | Check whether the Chocolatey package manager (choco) is on PATH and report its version. |
| `poetry` | Poetry | Report the Poetry version and size of its configured cache and virtualenv directories. |
| `glow` | Glow | Check for Glow, the terminal Markdown reader. |
| `jvm-build` | JVM build tools | Report the versions of Maven and Gradle found on PATH. |
| `deno` | Deno | Check the Deno runtime version and its global command directory on PATH. |
| `php-env` | PHP and Composer | Report the PHP CLI and optional Composer versions on PATH. |
| `postgres` | PostgreSQL client | Check whether psql is on PATH and report the installed client version. |
| `cloud-cli` | Cloud CLIs | Check which of aws, az and gcloud are on PATH and report their versions. |
| `ruby-env` | Ruby toolchain | Report the Ruby, RubyGems, and Bundler versions on PATH. |
| `aws_cli` | AWS CLI | Check the AWS CLI version and whether AWS_PROFILE or a local config file is present. |
| `scoop` | Scoop | Check that Scoop's shims directory is on PATH and that its shims point to existing apps. |
| `winget` | WinGet | Report WinGet health and available upgrades for common developer packages. |
| `cpp-tools` | C++ build tools | Report CMake, Ninja, Clang, and compiler cache tools and check for a CMake build backend. |
| `ide-cli` | Editor CLI launchers | Check editor launchers on PATH and common Windows installations missing a launcher. |
| `docker` | Docker engine | Check whether Docker is on PATH and its configured engine responds. |
| `conda` | Conda environment | Detect Conda-family tools and warn when an active environment may override a project interpreter. |
| `podman` | Podman | Check whether Podman is on PATH and its Podman machine is running. |
| `torch-cuda` | PyTorch CUDA build | Compare the CUDA runtime a PyTorch wheel was built for with the driver's CUDA ceiling. |
| `msvc` | Visual Studio C++ Build Tools | Check for the MSVC compiler, its matching linker, and Visual Studio C++ installations. |
| `homebrew` | Homebrew | Check the installed Homebrew prefix and its bin directory on PATH. |
| `xcode-clt` | Xcode command-line tools | Check that macOS has an existing developer directory selected by xcode-select. |
| `java-android` | Java and Android SDK | Check JAVA_HOME, Android SDK locations, and Java and ADB PATH precedence. |
| `playwright` | Playwright Browsers | Check whether Playwright is installed and browser binaries exist in the Playwright cache. |
| `starship-config` | Starship configuration | Validate the TOML syntax of the Starship prompt configuration. |
| `python-env` | Python project environment | Check active Python environments, the project .venv, and pip install defaults. |
| `local-dbs` | Local database tools and ports | Check for local database clients and listeners on their common TCP ports. |

## Windows

| ID | Check | What it inspects |
| --- | --- | --- |
| `long-paths` | Windows Long Paths | Verify Win32 LongPathsEnabled registry setting (prevents MAX_PATH 260-char errors). |
| `encoding` | Windows console encoding | Check the Windows console code page and Python UTF-8 mode. |
| `powershell-policy` | PowerShell execution policy | Inspect the effective Windows PowerShell execution policy and user profile size. |
| `symlinks` | Developer Mode & Symlinks | Verify non-admin symlink creation (required by pnpm, uv, git, and monorepos). |
| `power-plan` | Windows Power Plan | Read the active Windows power plan and warn when Power Saver may throttle builds. |
| `paging-file` | Windows Paging File | Check whether the Windows paging file (virtual memory) is enabled and adequately sized. |
| `windows-terminal` | Windows Terminal Settings | Validate Windows Terminal settings.json and inspect the default profile's font. |
| `wsl` | WSL2 Status | Check whether WSL is available and list installed Linux distributions. |
| `wslconfig` | WSL2 Memory Limit | Check whether .wslconfig caps WSL2 memory and swap so Vmmem cannot take all host RAM. |
| `pending-reboot` | Pending Windows reboot | Inspect registry indicators that a Windows reboot may be needed before installing tools. |
| `clock-sync` | Windows clock synchronization | Check whether Windows Time is disabled or reports a significant phase offset. |
| `virtualization` | Windows virtualization | Inspect the Windows hypervisor and CPU firmware virtualization flags. |
| `recent-crashes` | Recent developer tool crashes | Count development-tool application crashes in the Windows event log over the last 24 hours. |
| `dev-drive` | Windows Dev Drive | Check local ReFS volumes for Windows Dev Drive configuration. |
