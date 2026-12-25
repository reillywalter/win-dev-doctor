"""Exercise the standalone HTML export through the check CLI."""

from __future__ import annotations

import os
import subprocess
import sys
from html import unescape
from html.parser import HTMLParser
from types import SimpleNamespace

import pytest
from typer.testing import CliRunner

from win_dev_doctor.cli import app
from win_dev_doctor.models import CheckResult, Status
from win_dev_doctor.project_config import ProjectConfig
from win_dev_doctor.reporter import render_html_report

USER = "fixture-user"
HOST = "fixture-host"
TOKEN = "sk-" + "x" * 20
FINDING = f"C:\\Users\\{USER}\\project on {HOST}: {TOKEN} <script>bad</script>"


class ReportParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.tags: list[tuple[str, dict]] = []

    def handle_starttag(self, tag, attrs) -> None:
        self.tags.append((tag, dict(attrs)))


@pytest.fixture
def results(monkeypatch) -> list[CheckResult]:
    data = [
        CheckResult("healthy", "Healthy", "runtime", Status.OK, "Ready"),
        CheckResult("warning", "Warning", "runtime", Status.WARN, FINDING, [FINDING], FINDING),
        CheckResult("failed", "Failed", "runtime", Status.FAIL, "Cannot run"),
        CheckResult("note", "Note", "runtime", Status.INFO, "Optional", ["Additional information"]),
    ]
    monkeypatch.setattr("win_dev_doctor.cli._project_settings", ProjectConfig)
    monkeypatch.setattr(
        "win_dev_doctor.cli.discover_checks",
        lambda selected: [
            SimpleNamespace(run=lambda result=result: result)
            for result in data
            if selected is None or result.check_id in selected
        ],
    )
    monkeypatch.setattr("win_dev_doctor.reporter.getpass.getuser", lambda: USER)
    monkeypatch.setattr("win_dev_doctor.reporter.socket.gethostname", lambda: HOST)
    monkeypatch.setattr("win_dev_doctor.reporter.platform.platform", lambda: "Synthetic OS")
    return data


def test_check_html_is_one_redacted_self_contained_document(results) -> None:
    result = CliRunner().invoke(app, ["check", "--format", "HTML", "--sort", "name"])
    assert result.exit_code == 0, result.output
    doc = result.stdout
    assert doc.startswith("<!DOCTYPE html>")
    assert doc.count("<!DOCTYPE html>") == 1
    assert doc.strip().endswith("</html>")
    assert all(value not in doc for value in (USER, HOST, TOKEN, "<script>bad</script>"))
    assert "&lt;USER&gt;" in doc
    assert "&lt;HOST&gt;" in doc
    assert "&lt;TOKEN&gt;" in doc
    assert "&lt;script&gt;bad&lt;/script&gt;" in doc
    assert doc.index('class="chk-name">Failed') < doc.index('class="chk-name">Healthy')
    assert doc.index('class="chk-name">Healthy') < doc.index('class="chk-name">Note')
    assert doc.index('class="chk-name">Note') < doc.index('class="chk-name">Warning')
    parser = ReportParser()
    parser.feed(doc)
    assert sum(tag == "details" for tag, _ in parser.tags) == 2
    assert sum(tag == "summary" for tag, _ in parser.tags) == 2
    assert any(tag == "button" and attrs.get("id") == "theme-toggle" for tag, attrs in parser.tags)
    assert all("src" not in attrs and "href" not in attrs for _, attrs in parser.tags)


@pytest.mark.parametrize(
    ("only", "strict", "expected"),
    [("healthy", True, 0), ("warning", False, 0), ("warning", True, 1), ("failed", True, 1)],
)
def test_check_html_strict_exit_and_selection(results, only, strict, expected) -> None:
    flags = ["check", "--format", "html", "--only", only]
    if strict:
        flags.append("--strict")
    result = CliRunner().invoke(app, flags)
    assert result.exit_code == expected, result.output
    assert result.stdout.count('class="chk-name"') == 1
    assert result.stdout.strip().endswith("</html>")


@pytest.mark.parametrize("flags", [["--json"], ["--clipboard"], ["--sarif-location", "README.md"]])
def test_check_html_conflicting_flags(results, flags) -> None:
    result = CliRunner().invoke(app, ["check", "--format", "html", *flags])
    assert result.exit_code == 2
    assert "<!DOCTYPE html>" not in result.output


def test_reporter_collapses_details_and_redacts_metadata(results) -> None:
    result = CheckResult(FINDING, FINDING, FINDING, Status.WARN, "summary", [FINDING], FINDING)
    doc = render_html_report([result])
    assert all(value not in doc for value in (USER, HOST, TOKEN, "<script>bad</script>"))
    assert "<details" in doc
    assert "<summary>" in doc
    assert "&lt;script&gt;bad&lt;/script&gt;" in doc


@pytest.mark.parametrize("sample", ["café", "中文 ✓"])
def test_check_html_stdout_is_utf8_compatible_on_legacy_codepages(sample) -> None:
    # Launch the real command with a CP1252 text stream as on older Windows
    # consoles. CliRunner's capture stream can silently replace characters.
    script = """
import sys
from types import SimpleNamespace
from unittest.mock import patch
from win_dev_doctor.cli import main
from win_dev_doctor.models import CheckResult, Status
from win_dev_doctor.project_config import ProjectConfig

result = CheckResult("fixture", "Fixture", "test", Status.WARN, sys.argv[1])
sys.argv = ["wdd", "check", "--format", "html"]
with (
    patch("win_dev_doctor.cli._project_settings", ProjectConfig),
    patch("win_dev_doctor.cli.discover_checks", lambda _: [SimpleNamespace(run=lambda: result)]),
    patch("win_dev_doctor.reporter.getpass.getuser", lambda: "fixture-user"),
    patch("win_dev_doctor.reporter.socket.gethostname", lambda: "fixture-host"),
    patch("win_dev_doctor.reporter.platform.platform", lambda: "Synthetic OS"),
):
    main()
"""
    process = subprocess.run(
        [sys.executable, "-c", script, sample],
        env={**os.environ, "PYTHONIOENCODING": "cp1252:strict", "PYTHONUTF8": "0"},
        capture_output=True,
        check=False,
        timeout=15,
    )
    assert process.returncode == 0, process.stderr
    assert process.stdout.isascii()
    document = process.stdout.decode("utf-8")
    assert '<meta charset="utf-8"' in document
    assert sample in unescape(document)
    # Character references are decoded in HTML text but not in script/style
    # raw-text elements. Those template sections must stay plain ASCII.
    for tag in ("style", "script"):
        content = document.split(f"<{tag}>", 1)[1].split(f"</{tag}>", 1)[0]
        assert "&#" not in content
