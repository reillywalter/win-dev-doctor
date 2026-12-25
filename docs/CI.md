# GitHub Actions CI Integration

`win-dev-doctor` (`wdd`) can run in GitHub Actions to verify runner health, catch environment drift, and publish findings to GitHub Code Scanning (SARIF) or test dashboards (JUnit XML).

## Quick start: SARIF upload to GitHub Code Scanning

Run `wdd check --format sarif` and upload the generated `.sarif` file with `github/codeql-action/upload-sarif`.

```yaml
name: Environment Health Check

on:
  push:
    branches: [main]
  pull_request:
  workflow_dispatch:

permissions:
  contents: read
  security-events: write

jobs:
  wdd-check:
    runs-on: windows-latest
    steps:
      - name: Checkout repository
        uses: actions/checkout@v4

      - name: Set up Python
        uses: actions/setup-python@v5
        with:
          python-version: "3.12"

      - name: Install win-dev-doctor
        run: pip install win-dev-doctor

      - name: Run checks and emit SARIF
        continue-on-error: true
        run: |
          wdd check --format sarif --sarif-location README.md --no-color > wdd-results.sarif

      - name: Upload SARIF to GitHub Code Scanning
        uses: github/codeql-action/upload-sarif@v3
        if: always()
        with:
          sarif_file: wdd-results.sarif
          category: win-dev-doctor
```

### Why `--sarif-location` matters

GitHub Code Scanning requires SARIF results to reference a repository-relative file path. Pass `--sarif-location <path>` pointing to an existing repository-relative file (such as `README.md`, `pyproject.toml`, or `.wdd.toml`) so findings attach cleanly to your repository in the Security tab.

## Failing a build on warnings (`--strict`)

By default, `wdd check` exits `0` when checks return `OK`, `INFO`, or `WARN`, and exits `1` when any check returns `FAIL`.

To treat warnings as CI failures as well, pass `--strict` (alias: `--fail-on-warn`):

```yaml
      - name: Run strict toolchain checks
        run: wdd check --only path,git,python_env,node_managers --strict --plain --no-color
```

## JUnit XML for test-report UIs

If your CI pipeline aggregates JUnit XML reports, use `--format junit`:

```yaml
      - name: Run checks (JUnit XML)
        run: wdd check --format junit --no-color > wdd-junit.xml

      - name: Upload JUnit report
        uses: actions/upload-artifact@v4
        if: always()
        with:
          name: wdd-junit-report
          path: wdd-junit.xml
```

## Standalone HTML for visual reports

To save a self-contained, redacted dashboard for viewing or sharing:

```powershell
wdd check --format html > wdd-report.html
```

The report works offline, with light/dark themes and expandable check details.
Add `--strict` to fail the CI step for warnings or failures while still writing
the full HTML artifact. Review the report before sharing: automatic redaction
cannot recognize every secret. With `--watch`, stderr progress is not redacted;
redirect stdout only, not `2>&1`.

## Sharing team rules with `.wdd.toml`

Commit a `.wdd.toml` file in your repository root so both local developers and CI enforce the same checks and tool version prefixes:

```toml
checks = ["path", "long_paths", "git_config", "dev_tools"]
ignore = ["ollama", "lm_studio"]
dev_ports = [3000, 5173, 8000]

[tool_versions]
node = "22"
python = "3.12"
```

## Useful CI flags

| Flag | Purpose |
| --- | --- |
| `--format sarif` | Emit SARIF 2.1.0 JSON for GitHub Code Scanning |
| `--sarif-location <file>` | Attach SARIF findings to an existing repo-relative file |
| `--format junit` | Emit JUnit XML for test-report aggregators |
| `--format html` | Emit a standalone, redacted HTML report |
| `--json` | Emit raw JSON for custom scripts or `jq` gates |
| `--strict` / `--fail-on-warn` | Exit `1` if any check returns `WARN` or `FAIL` |
| `--only <ids>` | Run a comma-separated subset of checks |
| `--category <name>` | Run only checks in a specific category (e.g. `toolchain`, `windows`) |
| `--parallel` | Run up to four checks concurrently while preserving output order |
| `--timeout <seconds>` | Fail any check exceeding the timeout (or set `WDD_CHECK_TIMEOUT`) |
| `--no-color` / `--plain` | Disable ANSI colors and use plain ASCII output for CI logs (`NO_COLOR` is also honored) |
