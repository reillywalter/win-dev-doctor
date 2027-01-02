"""Report local AWS CLI configuration signals without reading credentials."""

from __future__ import annotations

import os
from pathlib import Path

from win_dev_doctor.checks.dev_tools import PROBE_REASON_MISSING, probe_tool
from win_dev_doctor.models import BaseCheck, CheckResult, Status


class AwsCliCheck(BaseCheck):
    id = "aws_cli"
    name = "AWS CLI"
    category = "toolchain"
    description = "Check the AWS CLI version and whether AWS_PROFILE or a local config file is present."
    order = 85

    def run(self) -> CheckResult:
        probe = probe_tool("aws", ["aws", "--version"])
        if probe.reason == PROBE_REASON_MISSING:
            return CheckResult(self.id, self.name, self.category, Status.INFO, "AWS CLI not on PATH")
        if not probe.version:
            return CheckResult(
                self.id,
                self.name,
                self.category,
                Status.WARN,
                "Could not read the AWS CLI version",
                fix_hint="Run aws --version to check the installation.",
            )

        version = probe.version.split()[0]
        if not version.startswith("aws-cli/2."):
            return CheckResult(
                self.id,
                self.name,
                self.category,
                Status.WARN,
                "Expected AWS CLI v2",
                fix_hint="Check which aws executable is first on PATH.",
            )

        # A profile name or config path may identify a user or account. Report only presence.
        if os.getenv("AWS_PROFILE", "").strip():
            return CheckResult(self.id, self.name, self.category, Status.OK, "AWS_PROFILE is set", [version])
        try:
            override = os.getenv("AWS_CONFIG_FILE")
            config = Path(override).expanduser() if override else Path.home() / ".aws" / "config"
            present = config.is_file()
        except (OSError, RuntimeError):
            return CheckResult(
                self.id,
                self.name,
                self.category,
                Status.WARN,
                "Could not check the AWS config file",
                [version],
            )
        if present:
            return CheckResult(
                self.id, self.name, self.category, Status.OK, "AWS config file found", [version]
            )
        return CheckResult(
            self.id,
            self.name,
            self.category,
            Status.INFO,
            "AWS_PROFILE is unset and no AWS config file was found",
            [version],
        )
