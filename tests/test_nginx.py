"""Tests for the nginx version check."""

from __future__ import annotations

import subprocess
from unittest.mock import Mock

import pytest

from win_dev_doctor.checks import nginx
from win_dev_doctor.models import Status
from win_dev_doctor.registry import discover_checks

EXE = r"C:\Program Files\nginx\nginx.exe"
VERSION = "nginx version: nginx/1.28.0\n"


def test_missing_nginx_is_optional(monkeypatch):
    monkeypatch.setattr(nginx.shutil, "which", lambda _: None)
    run = Mock()
    monkeypatch.setattr(nginx.subprocess, "run", run)
    assert nginx.NginxCheck().run().status is Status.INFO
    run.assert_not_called()


@pytest.mark.parametrize("stdout, stderr", [("", VERSION), (VERSION, ""), ("", "notice\n" + VERSION)])
def test_reports_version_from_resolved_executable(monkeypatch, stdout, stderr):
    monkeypatch.setattr(nginx.shutil, "which", lambda _: EXE)
    run = Mock(return_value=subprocess.CompletedProcess([], 0, stdout, stderr))
    monkeypatch.setattr(nginx.subprocess, "run", run)
    result = nginx.NginxCheck().run()
    assert result.status is Status.OK
    assert "nginx/1.28.0" in result.summary
    assert run.call_args.args[0] == [EXE, "-v"]
    assert run.call_args.kwargs["timeout"] == 3


@pytest.mark.parametrize(
    "response",
    [
        subprocess.CompletedProcess([], 1, "", VERSION),
        subprocess.CompletedProcess([], 0, "", ""),
        subprocess.CompletedProcess([], 0, "", "unexpected output"),
        OSError(),
        subprocess.TimeoutExpired(EXE, 3),
    ],
)
def test_unreadable_version_warns(monkeypatch, response):
    monkeypatch.setattr(nginx.shutil, "which", lambda _: EXE)
    run = Mock(side_effect=response) if isinstance(response, Exception) else Mock(return_value=response)
    monkeypatch.setattr(nginx.subprocess, "run", run)
    result = nginx.NginxCheck().run()
    assert result.status is Status.WARN
    assert "nginx -v" in result.fix_hint


def test_nginx_is_discovered():
    assert "nginx" in {check.id for check in discover_checks()}
