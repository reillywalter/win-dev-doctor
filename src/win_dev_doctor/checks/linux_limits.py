"""Check Linux inotify and open-file limits used by development watchers."""

from __future__ import annotations

import sys
from pathlib import Path

from win_dev_doctor.models import BaseCheck, CheckResult, Status

MIN_USER_WATCHES = 524_288
MIN_NOFILE = 4_096
WATCHES_PATH = Path("/proc/sys/fs/inotify/max_user_watches")


def read_max_user_watches(path: Path = WATCHES_PATH) -> int | None:
    try:
        return int(path.read_text(encoding="utf-8").strip())
    except (OSError, ValueError):
        return None


def read_nofile_limit() -> tuple[int, int] | None:
    try:
        import resource

        return resource.getrlimit(resource.RLIMIT_NOFILE)
    except (ImportError, OSError, ValueError):
        return None


class LinuxLimitsCheck(BaseCheck):
    id = "linux-limits"
    name = "Linux Watcher Limits"
    category = "performance"
    description = "Check inotify max_user_watches and the open-file limit on Linux/WSL."
    order = 77

    def run(self) -> CheckResult:
        if sys.platform != "linux":
            return CheckResult(
                check_id=self.id,
                name=self.name,
                category=self.category,
                status=Status.INFO,
                summary="Skipped (Linux/WSL only)",
            )

        warnings: list[str] = []
        details: list[str] = []
        watches = read_max_user_watches()
        if watches is None:
            details.append(f"Could not read {WATCHES_PATH}")
        else:
            details.append(f"fs.inotify.max_user_watches={watches}")
            if watches < MIN_USER_WATCHES:
                warnings.append(
                    f"max_user_watches is {watches}; {MIN_USER_WATCHES:,} is recommended for large projects"
                )

        nofile = read_nofile_limit()
        if nofile is None:
            details.append("Could not read RLIMIT_NOFILE")
        else:
            soft, hard = nofile
            details.append(f"RLIMIT_NOFILE soft={soft}, hard={hard}")
            if 0 <= soft < MIN_NOFILE:
                warnings.append(
                    f"Open-file soft limit is {soft}; {MIN_NOFILE:,} is recommended"
                )

        if warnings:
            return CheckResult(
                check_id=self.id,
                name=self.name,
                category=self.category,
                status=Status.WARN,
                summary=f"{len(warnings)} Linux watcher limit(s) may be too low",
                details=warnings + details,
                fix_hint=(
                    "Raise fs.inotify.max_user_watches to "
                    f"{MIN_USER_WATCHES:,} via sysctl and run `ulimit -n {MIN_NOFILE:,}` "
                    "in shells that start your dev servers."
                ),
            )

        if watches is None and nofile is None:
            return CheckResult(
                check_id=self.id,
                name=self.name,
                category=self.category,
                status=Status.INFO,
                summary="Linux limits could not be read in this environment",
                details=details,
            )

        return CheckResult(
            check_id=self.id,
            name=self.name,
            category=self.category,
            status=Status.OK,
            summary="Linux inotify and open-file limits look sufficient",
            details=details,
        )
