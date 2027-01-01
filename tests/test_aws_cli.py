"""AWS CLI checks use synthetic profiles and never contact AWS."""

import subprocess
from pathlib import Path

import pytest

from win_dev_doctor.checks import aws_cli, dev_tools
from win_dev_doctor.models import Status


@pytest.fixture
def aws(monkeypatch, tmp_path):
    monkeypatch.delenv("AWS_PROFILE", raising=False)
    monkeypatch.delenv("AWS_CONFIG_FILE", raising=False)
    monkeypatch.setattr(Path, "home", lambda: tmp_path)
    monkeypatch.setattr(dev_tools.shutil, "which", lambda name: "aws.exe")

    def run(cmd, **kwargs):
        assert cmd == ["aws", "--version"]
        assert kwargs["timeout"] > 0
        return subprocess.CompletedProcess(cmd, 0, "", "aws-cli/2.32.0 Python/3.13")

    monkeypatch.setattr(dev_tools.subprocess, "run", run)
    return aws_cli.AwsCliCheck()


def test_optional_cli_missing(aws, monkeypatch):
    monkeypatch.setattr(dev_tools.shutil, "which", lambda name: None)
    assert aws.run().status is Status.INFO


def test_profile_name_stays_private(aws, monkeypatch):
    monkeypatch.setenv("AWS_PROFILE", "private-profile")
    result = aws.run()
    assert result.status is Status.OK
    assert result.details == ["aws-cli/2.32.0"]
    assert "private-profile" not in str(result.to_dict())


def test_config_location_and_override(aws, monkeypatch, tmp_path):
    monkeypatch.setenv("AWS_PROFILE", " ")
    assert aws.run().status is Status.INFO
    (tmp_path / ".aws").mkdir()
    (tmp_path / ".aws" / "config").touch()
    assert aws.run().status is Status.OK
    other = tmp_path / "private-path"
    monkeypatch.setenv("AWS_CONFIG_FILE", str(other))
    assert aws.run().status is Status.INFO
    other.touch()
    result = aws.run()
    assert result.status is Status.OK
    assert "private-path" not in str(result.to_dict())


def test_v1_warns(aws, monkeypatch):
    def run(cmd, **kwargs):
        return subprocess.CompletedProcess(cmd, 0, "aws-cli/1.29.0", "")

    monkeypatch.setattr(dev_tools.subprocess, "run", run)
    assert aws.run().status is Status.WARN


def test_version_timeout(aws, monkeypatch):
    def run(cmd, **kwargs):
        raise subprocess.TimeoutExpired(cmd, kwargs["timeout"])

    monkeypatch.setattr(dev_tools.subprocess, "run", run)
    assert aws.run().status is Status.WARN
