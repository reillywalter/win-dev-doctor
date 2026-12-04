"""Check Git LFS installation and initialized Git filters."""

from __future__ import annotations

import shutil
import subprocess

from win_dev_doctor.models import BaseCheck, CheckResult, Status


def _git_lfs_env() -> str | None:
    try:
        proc = subprocess.run(
            ["git", "lfs", "env"],
            capture_output=True,
            text=True,
            timeout=5,
            check=False,
        )
    except (OSError, subprocess.SubprocessError):
        return None
    if proc.returncode != 0:
        return None
    return proc.stdout or ""


def filters_initialized(env_output: str) -> bool:
    """Return True when the LFS smudge filter points at git-lfs."""
    output = env_output.lower()
    return any(
        "filter.lfs.smudge" in line and "git-lfs smudge" in line
        for line in output.splitlines()
    )


class GitLfsCheck(BaseCheck):
    id = "git-lfs"
    name = "Git LFS"
    category = "toolchain"
    description = "Check whether Git LFS is installed and its smudge filter is initialized."
    order = 41

    def run(self) -> CheckResult:
        if not shutil.which("git") or not shutil.which("git-lfs"):
            return CheckResult(
                check_id=self.id,
                name=self.name,
                category=self.category,
                status=Status.INFO,
                summary="Git LFS is not installed or not on PATH (skipped)",
                fix_hint="Install Git LFS from https://git-lfs.github.com/ if your repositories use LFS.",
            )

        env_output = _git_lfs_env()
        if env_output is None:
            return CheckResult(
                check_id=self.id,
                name=self.name,
                category=self.category,
                status=Status.WARN,
                summary="Git LFS is installed but `git lfs env` could not be read",
                fix_hint="Run `git lfs install` and verify it with `git lfs env`.",
            )

        if not filters_initialized(env_output):
            return CheckResult(
                check_id=self.id,
                name=self.name,
                category=self.category,
                status=Status.WARN,
                summary="Git LFS smudge filter is not initialized",
                details=["`git lfs env` did not show filter.lfs.smudge configured to git-lfs."],
                fix_hint="Run `git lfs install` to initialize the Git filters, then re-run wdd check.",
            )

        return CheckResult(
            check_id=self.id,
            name=self.name,
            category=self.category,
            status=Status.OK,
            summary="Git LFS is installed and its smudge filter is initialized",
        )
