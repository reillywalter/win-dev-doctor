# Contributing to `win-dev-doctor`

Thanks for helping make Windows development smoother!

`win-dev-doctor` is built around a **1 file = 1 check** plugin architecture. Adding a new check takes under 5 minutes and requires **zero central registration**.

## Quickstart (Dev Setup)

```powershell
git clone https://github.com/reillywalter/win-dev-doctor.git
cd win-dev-doctor
uv sync --extra dev
uv run pytest
uv run wdd check
```

## Add a New Check

Checks are small plugins: a concrete `BaseCheck` subclass with a unique, non-empty `id` in `src/win_dev_doctor/checks/` is discovered automatically. There is no central registration file to edit. Browse the [built-in checks reference](docs/CHECKS.md) first so your check complements existing coverage.

### 1. Choose a stable ID and describe the check

Use a short lowercase ID for `--only` and a clear name/category for the UI. Keep the check focused on one diagnostic. Set `description` to explain what it inspects; the reference page is generated from these registry fields.

### 2. Implement the check behind safe boundaries

The existing SQLite CLI check is a compact example. It treats an optional tool being absent as informational, reports a failed version query as a warning, and includes an actionable hint:

```python
import shutil
import subprocess

from win_dev_doctor.models import BaseCheck, CheckResult, Status


def _sqlite_version() -> str | None:
    try:
        proc = subprocess.run(
            ["sqlite3", "--version"],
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


class SqliteCliCheck(BaseCheck):
    id = "sqlite3"
    name = "SQLite CLI"
    category = "toolchain"
    description = "Check whether the sqlite3 command-line shell is on PATH and report its version."
    order = 46

    def run(self) -> CheckResult:
        if not shutil.which("sqlite3"):
            return CheckResult(
                check_id=self.id,
                name=self.name,
                category=self.category,
                status=Status.INFO,
                summary="sqlite3 is not installed or not on PATH (skipped)",
                fix_hint=(
                    "Install it with `winget install SQLite.SQLite` "
                    "if you inspect SQLite databases from the terminal."
                ),
            )

        version = _sqlite_version()
        if version is None:
            return CheckResult(
                check_id=self.id,
                name=self.name,
                category=self.category,
                status=Status.WARN,
                summary="sqlite3 is on PATH but `sqlite3 --version` could not be read",
                fix_hint="Run `sqlite3 --version` in a terminal to see the error, or reinstall sqlite3.",
            )

        return CheckResult(
            check_id=self.id,
            name=self.name,
            category=self.category,
            status=Status.OK,
            summary=f"sqlite3 is installed ({version})",
        )
```

Keep subprocesses bounded with a timeout, check return codes, and convert expected OS or command failures into a `CheckResult`; do not let a missing optional tool crash the whole scan. Use `INFO` for an optional check that does not apply, `WARN` for a problem that may degrade development, and `FAIL` when the check finds a required condition is broken. Put a concise remedy in `fix_hint` when one is known.

### 3. Add mocked tests

Create `tests/test_<check>.py`. Stub every OS or subprocess boundary so tests are fast and deterministic on Windows, Linux, and macOS. The SQLite tests demonstrate the pattern:

```python
from win_dev_doctor.checks import sqlite_cli
from win_dev_doctor.models import Status


def test_missing_sqlite3_is_information(monkeypatch):
    monkeypatch.setattr(sqlite_cli.shutil, "which", lambda _: None)

    result = sqlite_cli.SqliteCliCheck().run()

    assert result.status is Status.INFO
    assert "not installed" in result.summary


def test_installed_sqlite3_reports_version(monkeypatch):
    monkeypatch.setattr(sqlite_cli.shutil, "which", lambda _: "fake/sqlite3")
    monkeypatch.setattr(sqlite_cli, "_sqlite_version", lambda: "3.45.1")

    result = sqlite_cli.SqliteCliCheck().run()

    assert result.status is Status.OK
    assert "3.45.1" in result.summary
```

Also cover warning or failure paths, useful `fix_hint` values, and registry discovery where relevant. For the SQLite example, `tests/test_sqlite_cli.py` includes a discovery test; you do not need to add a registration entry elsewhere.

### 4. Check it locally

After adding or changing check metadata, regenerate both check indexes:

```powershell
uv run python scripts/generate_checks_reference.py
uv run python scripts/generate_checks_table.py
```

```powershell
uv run wdd list
uv run wdd check --only <your-id> --verbose
uv run ruff check src tests
uv run pytest
```

Run the focused test while iterating, then run the full suite before opening a PR. Review the diff and note if platform-specific behavior was tested only with mocks.
## PR Quick-Reference Checklist

- [ ] Regenerate the checks reference: `uv run python scripts/generate_checks_reference.py`
- [ ] Regenerate the checks table: `uv run python scripts/generate_checks_table.py`
- [ ] Run lint: `uv run ruff check src tests`
- [ ] Run tests: `uv run pytest`
- [ ] Review the diff and note whether platform checks were mocked or run on Windows.

## Human & AI-Assisted Contributions

Whether you write every line by hand or pair with an AI coding assistant (Claude Code, Cursor, Copilot, Codex, etc.), your PR is welcome here.

Just make sure that before opening a PR:
- You read through the diff and understand what it changes.
- Your code matches the existing repo style (concise, focused, no extra clutter).
- You run `uv run ruff check src tests` and `uv run pytest` locally, and mention in the PR description if you tested on Windows or via mocks on Linux/macOS.

## Ideas for Good First Checks
- `msvc`: Check Visual Studio Build Tools / C++ linker availability for Rust & Python native wheels.
- `docker`: Check Docker Desktop / WSL2 `.wslconfig` memory limits.
- `ssh`: Verify Windows OpenSSH Agent service status.
- `winget`: Check outdated developer packages via `winget upgrade`.
- `defender`: Check if dev workspace folders have Windows Defender exclusions.
- `powershell`: Check PowerShell execution policy and profile load time.
