"""Tests for CLI commands using Typer CliRunner."""

from __future__ import annotations

import json
from types import SimpleNamespace

import pytest
from rich.console import Console
from typer.testing import CliRunner

from win_dev_doctor import __version__
from win_dev_doctor.cli import app
from win_dev_doctor.models import CheckResult, Status

runner = CliRunner()


def test_list_json_metadata_without_running_checks(monkeypatch) -> None:
    check = SimpleNamespace(
        id="example", category="toolchain", name="Example Check",
        description='A "quoted" description with [brackets].',
        run=lambda: pytest.fail("Listing must not run diagnostics"),
    )
    monkeypatch.setattr("win_dev_doctor.cli.discover_checks", lambda: [check])

    result = runner.invoke(app, ["list", "--json"])

    assert result.exit_code == 0
    assert json.loads(result.stdout) == [{
        "id": "example", "category": "toolchain", "name": "Example Check",
        "description": 'A "quoted" description with [brackets].',
    }]


def test_list_json_empty_registry(monkeypatch) -> None:
    monkeypatch.setattr("win_dev_doctor.cli.discover_checks", lambda: [])

    result = runner.invoke(app, ["list", "--json"])

    assert result.exit_code == 0
    assert json.loads(result.stdout) == []


def _two_category_checks() -> list[SimpleNamespace]:
    return [
        SimpleNamespace(id="rust", category="toolchain", name="Rust Check", description="Rust"),
        SimpleNamespace(id="long-paths", category="windows", name="Long Paths", description="Paths"),
    ]


@pytest.mark.parametrize("value", ["toolchain", "Toolchain"])
def test_list_category_filters_json(monkeypatch, value: str) -> None:
    monkeypatch.setattr("win_dev_doctor.cli.discover_checks", _two_category_checks)

    result = runner.invoke(app, ["list", "--category", value, "--json"])

    assert result.exit_code == 0
    assert [item["id"] for item in json.loads(result.stdout)] == ["rust"]


def test_list_category_filters_table(monkeypatch) -> None:
    monkeypatch.setattr("win_dev_doctor.cli.discover_checks", _two_category_checks)

    result = runner.invoke(app, ["list", "--category", "windows"])

    assert result.exit_code == 0
    assert "long-paths" in result.stdout
    assert "rust" not in result.stdout


def test_list_unknown_category_is_empty(monkeypatch) -> None:
    monkeypatch.setattr("win_dev_doctor.cli.discover_checks", _two_category_checks)

    result = runner.invoke(app, ["list", "--category", "nope", "--json"])

    assert result.exit_code == 0
    assert json.loads(result.stdout) == []


@pytest.mark.parametrize("command", ["check", "path"])
def test_no_color_disables_forced_ansi_without_changing_default(monkeypatch, command) -> None:
    monkeypatch.setattr("win_dev_doctor.cli.console", Console(force_terminal=True, width=80))
    monkeypatch.setenv("FORCE_COLOR", "1")
    finding = CheckResult(
        check_id="stub", name="Stub", category="test", status=Status.WARN,
        summary="Example warning", details=["Some detail"], fix_hint="Example fix",
    )
    monkeypatch.setattr(
        "win_dev_doctor.cli.discover_checks", lambda selected: [SimpleNamespace(run=lambda: finding)]
    )
    monkeypatch.setattr(
        "win_dev_doctor.cli.inspect_path",
        lambda: SimpleNamespace(
            entries=["missing", "duplicate"], missing=["missing"], duplicates=["duplicate"],
            shadows={"python.exe": ["first", "second"]},
        ),
    )
    args = [command, "--verbose", "--strict"] if command == "check" else [command, "--all"]

    colored = runner.invoke(app, args, color=True)
    plain = runner.invoke(app, [*args, "--no-color"], color=True)
    colored_again = runner.invoke(app, args, color=True)

    assert colored.exit_code == plain.exit_code == colored_again.exit_code == int(command == "check")
    assert "\x1b[" in colored.stdout
    assert "\x1b[" not in plain.stdout
    assert "\x1b[" in colored_again.stdout
    assert ("Example warning" if command == "check" else "Missing directories") in plain.stdout
    assert ("Example fix" if command == "check" else "Shadowed binaries") in plain.stdout


def test_check_no_color_no_matching_checks(monkeypatch) -> None:
    monkeypatch.setattr("win_dev_doctor.cli.discover_checks", lambda selected: [])
    result = runner.invoke(app, ["check", "--no-color"], color=True)
    assert result.exit_code == 1
    assert "No matching checks found" in result.stdout
    assert "\x1b[" not in result.stdout


@pytest.mark.parametrize("command", ["check", "path"])
def test_no_color_json_remains_parseable(monkeypatch, command) -> None:
    monkeypatch.setenv("FORCE_COLOR", "1")
    result = runner.invoke(app, [command, "--no-color", "--json"], color=True)
    assert result.exit_code == 0
    assert "\x1b[" not in result.stdout
    assert isinstance(json.loads(result.stdout), list if command == "check" else dict)


def test_path_no_color_fix_output(monkeypatch) -> None:
    calls = []

    def fake_apply_fixes(**kwargs):
        calls.append(kwargs)
        return SimpleNamespace(path_plan=None, git_plan=None)

    monkeypatch.setattr("win_dev_doctor.cli.apply_fixes", fake_apply_fixes)
    monkeypatch.setenv("FORCE_COLOR", "1")
    result = runner.invoke(app, ["path", "--fix", "--yes", "--no-color"], color=True)
    assert result.exit_code == 0
    assert "Nothing to fix" in result.stdout
    assert "\x1b[" not in result.stdout
    assert calls == [{"dry_run": True, "fix_path": True, "fix_git": False}]


def test_version_flag() -> None:
    result = runner.invoke(app, ["--version"])
    assert result.exit_code == 0
    assert "win-dev-doctor" in result.stdout


def test_version_command() -> None:
    result = runner.invoke(app, ["version"])
    assert result.exit_code == 0
    assert result.stdout.strip() == f"win-dev-doctor {__version__}"


def test_version_short() -> None:
    result = runner.invoke(app, ["version", "--short"])
    assert result.exit_code == 0
    assert result.stdout.strip() == __version__


def test_version_verbose_shows_diagnostic_details(monkeypatch) -> None:
    monkeypatch.setattr("win_dev_doctor.cli.discover_checks", lambda: [object(), object()])
    result = runner.invoke(app, ["version", "--verbose"])
    assert result.exit_code == 0
    assert "Python:" in result.stdout
    assert "Platform:" in result.stdout
    assert "Checks: 2" in result.stdout


def test_list_command() -> None:
    result = runner.invoke(app, ["list"])
    assert result.exit_code == 0
    assert "path" in result.stdout
    assert "ports" in result.stdout
    assert "caches" in result.stdout


def test_check_json_subset() -> None:
    result = runner.invoke(app, ["check", "--only", "path,long-paths", "--json"])
    assert result.exit_code == 0
    data = json.loads(result.stdout)
    assert isinstance(data, list)
    assert [item["id"] for item in data] == ["path", "long-paths"]


@pytest.mark.parametrize("flag", ["--strict", "--fail-on-warn"])
@pytest.mark.parametrize("json_out", [False, True])
@pytest.mark.parametrize(
    "status, expected", [(Status.OK, 0), (Status.INFO, 0), (Status.WARN, 1), (Status.FAIL, 1)]
)
def test_check_strict_exit_code(
    monkeypatch, flag: str, json_out: bool, status: Status, expected: int
) -> None:
    finding = CheckResult(
        check_id="stub", name="Stub", category="test", status=status, summary="Example finding"
    )
    check = SimpleNamespace(run=lambda: finding)
    monkeypatch.setattr("win_dev_doctor.cli.discover_checks", lambda selected: [check])

    output_args = ["--json"] if json_out else []
    strict_result = runner.invoke(app, ["check", flag, *output_args])
    default_result = runner.invoke(app, ["check", *output_args])

    assert strict_result.exit_code == expected
    assert default_result.exit_code == int(not json_out and status == Status.FAIL)
    if json_out:
        assert json.loads(strict_result.stdout) == [finding.to_dict()]


@pytest.mark.parametrize("flag", ["--quiet", "-q"])
def test_check_quiet(monkeypatch, flag: str) -> None:
    python = CheckResult(
        check_id="python",
        name="Python Check",
        category="test",
        status=Status.OK,
        summary="Python is installed",
    )

    git = CheckResult(
        check_id="git",
        name="Git Check",
        category="test",
        status=Status.WARN,
        summary="Git configuration needs attention",
    )

    node = CheckResult(
        check_id="node",
        name="Node Check",
        category="test",
        status=Status.INFO,
        summary="No version manager found",
    )

    docker = CheckResult(
        check_id="docker",
        name="Docker Check",
        category="test",
        status=Status.FAIL,
        summary="Docker is unavailable",
    )

    checks = [
        SimpleNamespace(run=lambda: python),
        SimpleNamespace(run=lambda: git),
        SimpleNamespace(run=lambda: node),
        SimpleNamespace(run=lambda: docker),
    ]

    monkeypatch.setattr(
        "win_dev_doctor.cli.discover_checks",
        lambda selected: checks,
    )

    result = runner.invoke(app, ["check", flag])

    assert result.exit_code == 1
    assert "Python Check" not in result.stdout
    assert "Node Check" not in result.stdout
    assert "Git Check" in result.stdout
    assert "Docker Check" in result.stdout

    assert "Summary: 1 ok, 1 info, 1 warn, 1 fail" in result.stdout
    normal_result = runner.invoke(app, ["check"])

    assert normal_result.exit_code == 1
    assert "Python Check" in normal_result.stdout
    assert "Node Check" in normal_result.stdout
    assert "Git Check" in normal_result.stdout
    assert "Docker Check" in normal_result.stdout


def test_path_json() -> None:
    result = runner.invoke(app, ["path", "--json"])
    assert result.exit_code == 0
    data = json.loads(result.stdout)
    assert "total_entries" in data
    assert "missing" in data
    assert "duplicates" in data


def test_ports_json() -> None:
    result = runner.invoke(app, ["ports", "--json"])
    assert result.exit_code == 0
    data = json.loads(result.stdout)
    assert isinstance(data, list)


def test_report_markdown(tmp_path) -> None:
    out_file = tmp_path / "doctor.md"
    result = runner.invoke(app, ["report", "--output", str(out_file)])
    assert result.exit_code == 0
    content = out_file.read_text(encoding="utf-8")
    assert "# win-dev-doctor Report" in content
    assert "| Status | Check | Summary |" in content


def test_report_only_subset(tmp_path) -> None:
    out_file = tmp_path / "doctor.md"
    result = runner.invoke(app, ["report", "--output", str(out_file), "--only", "path,git"])
    assert result.exit_code == 0
    content = out_file.read_text(encoding="utf-8")
    assert "# win-dev-doctor Report" in content
    assert "| Status | Check | Summary |" in content
    assert "PATH Health" in content
    assert "Git Windows Config" in content
    assert "Active Dev Ports" not in content


def test_report_only_invalid() -> None:
    result = runner.invoke(app, ["report", "--only", "nonexistent"])
    assert result.exit_code == 1
    assert "No matching checks found" in result.stdout


def test_report_html_autodetect(tmp_path) -> None:
    out_file = tmp_path / "doctor.html"
    result = runner.invoke(app, ["report", "--output", str(out_file)])
    assert result.exit_code == 0
    content = out_file.read_text(encoding="utf-8")
    assert "<!DOCTYPE html>" in content
    assert "win-dev-<span>doctor</span> report" in content


def test_report_html_subset(tmp_path) -> None:
    out_file = tmp_path / "doctor.html"
    result = runner.invoke(app, ["report", "--output", str(out_file), "--only", "path,git"])
    assert result.exit_code == 0
    content = out_file.read_text(encoding="utf-8")
    assert "<!DOCTYPE html>" in content
    assert "win-dev-<span>doctor</span> report" in content
    assert "PATH Health" in content
    assert "Git Windows Config" in content
    assert "Active Dev Ports" not in content


def test_setup_dry_run_explicit_client(tmp_path, monkeypatch) -> None:
    monkeypatch.chdir(tmp_path)
    result = runner.invoke(app, ["setup", "--client", "claude-code", "--dry-run"])
    assert result.exit_code == 0
    assert "added" in result.stdout
    assert not (tmp_path / ".mcp.json").exists()


def test_config_json_lists_supported_clients(tmp_path, monkeypatch) -> None:
    monkeypatch.chdir(tmp_path)
    result = runner.invoke(app, ["config", "--json"])
    assert result.exit_code == 0
    payload = json.loads(result.stdout)
    ids = {item["id"] for item in payload}
    assert {"claude-desktop", "claude-code", "cursor", "vscode"}.issubset(ids)


def test_ports_watch_runs_one_cycle(monkeypatch) -> None:
    def _stop(_secs: float) -> None:
        raise KeyboardInterrupt

    monkeypatch.setattr("win_dev_doctor.cli.list_listening_ports", lambda **kwargs: [])
    monkeypatch.setattr("win_dev_doctor.cli.time.sleep", _stop)
    result = runner.invoke(app, ["ports", "--watch", "--interval", "0.2"])
    assert result.exit_code == 0


def test_report_bundle_creates_redacted_zip(tmp_path) -> None:
    import zipfile

    bundle_path = tmp_path / "diag.zip"
    result = runner.invoke(app, ["report", "--only", "path,git", "--bundle", str(bundle_path)])
    assert result.exit_code == 0
    assert bundle_path.exists()
    with zipfile.ZipFile(bundle_path, "r") as zf:
        names = set(zf.namelist())
        assert {"report.html", "report.md", "checks.json", "path.json"}.issubset(names)
        assert "<!DOCTYPE html>" in zf.read("report.html").decode("utf-8")
        checks_data = json.loads(zf.read("checks.json").decode("utf-8"))
        assert len(checks_data) == 2


def test_check_benchmark_json_includes_duration_ms() -> None:
    result = runner.invoke(app, ["check", "--only", "path", "--benchmark", "--json"])
    assert result.exit_code == 0
    payload = json.loads(result.stdout)
    assert len(payload) == 1
    assert isinstance(payload[0]["duration_ms"], float)
    assert payload[0]["duration_ms"] >= 0


def _make_stub_checks() -> list[SimpleNamespace]:
    items = [
        CheckResult(check_id="alpha-ok", name="Alpha OK", category="test", status=Status.OK, summary="ok"),
        CheckResult(
            check_id="zeta-warn", name="Zeta Warn", category="test", status=Status.WARN, summary="warn"
        ),
        CheckResult(
            check_id="mid-fail", name="Mid Fail", category="test", status=Status.FAIL, summary="fail"
        ),
        CheckResult(
            check_id="beta-info", name="Beta Info", category="test", status=Status.INFO, summary="info"
        ),
    ]
    return [SimpleNamespace(run=lambda r=res: r) for res in items]


@pytest.mark.parametrize(
    ("sort_arg", "expected_ids"),
    [
        ("default", ["alpha-ok", "zeta-warn", "mid-fail", "beta-info"]),
        ("status", ["mid-fail", "zeta-warn", "beta-info", "alpha-ok"]),
        ("name", ["alpha-ok", "beta-info", "mid-fail", "zeta-warn"]),
    ],
)
def test_check_sort_orders_json_and_table(monkeypatch, sort_arg: str, expected_ids: list[str]) -> None:
    monkeypatch.setattr("win_dev_doctor.cli.discover_checks", lambda selected: _make_stub_checks())

    json_res = runner.invoke(app, ["check", "--sort", sort_arg, "--json"])
    assert json_res.exit_code == 0
    assert [item["id"] for item in json.loads(json_res.stdout)] == expected_ids

    table_res = runner.invoke(app, ["check", "--sort", sort_arg, "--no-color"])
    assert table_res.exit_code == 1  # mid-fail is Status.FAIL
    names_in_order = {
        "alpha-ok": "Alpha OK",
        "zeta-warn": "Zeta Warn",
        "mid-fail": "Mid Fail",
        "beta-info": "Beta Info",
    }
    positions = [table_res.stdout.index(names_in_order[cid]) for cid in expected_ids]
    assert positions == sorted(positions)


def test_check_sort_rejects_invalid_mode() -> None:
    result = runner.invoke(app, ["check", "--sort", "bogus"])
    assert result.exit_code != 0
    assert "Invalid sort mode" in result.output
