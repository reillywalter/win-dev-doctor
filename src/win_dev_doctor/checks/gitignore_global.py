"""Check the configured global Git ignore file."""

from __future__ import annotations

import shutil
from pathlib import Path

from win_dev_doctor.checks.git_config import _git_config_get
from win_dev_doctor.models import BaseCheck, CheckResult, Status


class GitignoreGlobalCheck(BaseCheck):
    id = "gitignore-global"
    name = "Global Git Ignore"
    category = "toolchain"
    description = "Check whether Git's global excludes file is configured and exists."
    order = 42

    def run(self) -> CheckResult:
        if not shutil.which("git"):
            return CheckResult(
                check_id=self.id,
                name=self.name,
                category=self.category,
                status=Status.INFO,
                summary="git is not in PATH (skipped)",
                fix_hint="Install Git via `winget install Git.Git`.",
            )

        excludes_file = _git_config_get("core.excludesfile")
        if not excludes_file:
            return CheckResult(
                check_id=self.id,
                name=self.name,
                category=self.category,
                status=Status.INFO,
                summary="No global Git ignore file is configured (optional)",
                fix_hint="Set one with `git config --global core.excludesfile <path>` if needed.",
            )

        path = Path(excludes_file).expanduser()
        if not path.is_file():
            return CheckResult(
                check_id=self.id,
                name=self.name,
                category=self.category,
                status=Status.WARN,
                summary=f"Global Git ignore file does not exist: {path}",
                fix_hint="Create the configured file or update `core.excludesfile` to an existing path.",
            )

        return CheckResult(
            check_id=self.id,
            name=self.name,
            category=self.category,
            status=Status.OK,
            summary=f"Global Git ignore file exists: {path}",
        )
