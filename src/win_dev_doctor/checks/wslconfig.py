"""Check whether `%USERPROFILE%\\.wslconfig` caps WSL2 (and Docker Desktop) memory and swap."""

from __future__ import annotations

import re
import sys

from win_dev_doctor import fixer
from win_dev_doctor.checks.wsl import list_wsl_distros
from win_dev_doctor.fixer import plan_wslconfig_fixes
from win_dev_doctor.models import BaseCheck, CheckResult, Status

FIX_COMMAND = "wdd fix --wslconfig"


def _exceeds_ram(value: str, total: int) -> bool:
    match = re.fullmatch(r"([0-9]{1,18})\s*(MB|GB)\s*(?:[#;].*)?", value, re.IGNORECASE)
    if not match:
        return False
    unit = 1024**3 if match[2].upper() == "GB" else 1024**2
    return int(match[1]) * unit > total


class WslConfigCheck(BaseCheck):
    id = "wslconfig"
    name = "WSL2 Memory Limit"
    category = "windows"
    description = "Check whether .wslconfig caps WSL2 memory and swap so Vmmem cannot take all host RAM."
    order = 51

    def _result(self, status: Status, summary: str, **kwargs) -> CheckResult:
        return CheckResult(self.id, self.name, self.category, status, summary, **kwargs)

    def run(self) -> CheckResult:
        if sys.platform != "win32":
            return self._result(Status.INFO, "Skipped (Windows-only)")

        plan = plan_wslconfig_fixes()
        if plan is None:
            return self._result(Status.INFO, "Skipped (Windows-only)")
        if plan.error:
            return self._result(
                Status.WARN,
                f"Cannot read {plan.path.name} as UTF-8 text",
                details=[plan.error],
                fix_hint=f"Re-save {plan.path} as UTF-8, then run `{FIX_COMMAND}`.",
            )

        added = {key: value for _, key, value in plan.added}
        kept = {key: value for _, key, value in plan.kept}
        details = [f"{plan.path}: {key}={value}" for key, value in kept.items()]
        add_hint = ", ".join(f"{key}={added[key]}" for key in ("memory", "swap") if key in added)

        total = fixer._total_memory_bytes()
        oversized = [
            key
            for section, key, value in plan.kept
            if section == "wsl2" and key in ("memory", "swap") and _exceeds_ram(value, total)
        ]
        if oversized:
            return self._result(
                Status.WARN,
                f"WSL2 {' and '.join(oversized)} above physical RAM ({total / 1024**3:.1f} GiB)",
                details=details,
                fix_hint=f"Review {', '.join(oversized)} in the wsl2 section of {plan.path.name}.",
            )

        if "memory" in kept:
            swap = f"swap {kept['swap']}" if "swap" in kept else "swap not set (WSL default)"
            return self._result(
                Status.OK,
                f"WSL2 memory capped at {kept['memory']}, {swap}",
                details=details,
                fix_hint=f"Run `{FIX_COMMAND}` to add {add_hint}." if add_hint else None,
            )

        distros = list_wsl_distros()
        if not distros:
            return self._result(Status.INFO, "No WSL distros installed (skipped)")

        missing = "memory or swap" if "swap" in added else "memory"
        where = (
            f"{plan.path} does not exist" if plan.original is None else f"{plan.path} sets no {missing} limit"
        )
        return self._result(
            Status.WARN,
            f".wslconfig does not cap WSL2 {missing}; Vmmem may use up to half of host RAM",
            details=[where, *details],
            fix_hint=f"Run `{FIX_COMMAND}` to add {add_hint} (preview first with `--dry-run`).",
        )
