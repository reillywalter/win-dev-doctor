"""Warn when a persisted Windows PATH value nears its character limit."""

from __future__ import annotations

import sys

from win_dev_doctor.models import BaseCheck, CheckResult, Status

USER_PATH_LIMIT = 2048
SYSTEM_PATH_LIMIT = 4096
PATH_LIMITS = {"user": USER_PATH_LIMIT, "system": SYSTEM_PATH_LIMIT}
EARLY_WARN_RATIO = 0.8

_SYSTEM_ENVIRONMENT_KEY = r"SYSTEM\CurrentControlSet\Control\Session Manager\Environment"


def read_path_lengths() -> dict[str, int | None]:
    """Return the raw character length of the persisted User and System PATH values.

    Values are measured exactly as stored in the registry, without expanding
    `%VARIABLE%` references, because Windows truncates the raw value.
    """
    lengths: dict[str, int | None] = {"user": None, "system": None}
    if sys.platform != "win32":
        return lengths
    try:
        import winreg
    except ImportError:  # pragma: no cover - winreg is always available on Windows
        return lengths

    for scope, hive, subkey in (
        ("user", winreg.HKEY_CURRENT_USER, "Environment"),
        ("system", winreg.HKEY_LOCAL_MACHINE, _SYSTEM_ENVIRONMENT_KEY),
    ):
        try:
            with winreg.OpenKey(hive, subkey) as key:
                raw, _ = winreg.QueryValueEx(key, "Path")
        except OSError:
            continue
        if isinstance(raw, str):
            lengths[scope] = len(raw)
    return lengths


def _measured(lengths: dict[str, int | None]) -> str:
    return ", ".join(
        f"{scope.title()} {length}/{PATH_LIMITS[scope]}"
        for scope, length in lengths.items()
        if length is not None
    )


class PathLengthCheck(BaseCheck):
    id = "path-length"
    name = "PATH Length"
    category = "environment"
    description = (
        "Warn before the persisted User PATH (2048 chars) or System PATH (4096 chars) "
        "reaches the Windows length limit."
    )
    order = 15

    def run(self) -> CheckResult:
        if sys.platform != "win32":
            return CheckResult(
                check_id=self.id,
                name=self.name,
                category=self.category,
                status=Status.INFO,
                summary="Skipped (Windows-only)",
            )

        lengths = read_path_lengths()
        if all(length is None for length in lengths.values()):
            return CheckResult(
                check_id=self.id,
                name=self.name,
                category=self.category,
                status=Status.INFO,
                summary="PATH registry values unavailable or access restricted",
            )

        details = [
            f"{scope.title()} PATH is {length} chars (limit {PATH_LIMITS[scope]})"
            for scope, length in lengths.items()
            if length is not None
        ]
        fix_hint = (
            "Run `wdd fix --dry-run` to preview PATH cleanup, then `wdd fix` to back up and "
            "remove missing or duplicate User PATH entries. Shorten System PATH entries in "
            "System Properties -> Environment Variables."
        )
        over_limit = [
            scope
            for scope, length in lengths.items()
            if length is not None and length > PATH_LIMITS[scope]
        ]
        near_limit = [
            scope
            for scope, length in lengths.items()
            if length is not None and PATH_LIMITS[scope] * EARLY_WARN_RATIO < length <= PATH_LIMITS[scope]
        ]

        if over_limit:
            names = " and ".join(scope.title() for scope in over_limit)
            return CheckResult(
                check_id=self.id,
                name=self.name,
                category=self.category,
                status=Status.FAIL,
                summary=f"{names} PATH is past the Windows limit ({_measured(lengths)})",
                details=details,
                fix_hint=fix_hint,
            )
        if near_limit:
            return CheckResult(
                check_id=self.id,
                name=self.name,
                category=self.category,
                status=Status.WARN,
                summary=f"PATH is nearing the Windows limit ({_measured(lengths)})",
                details=details,
                fix_hint=fix_hint,
            )
        return CheckResult(
            check_id=self.id,
            name=self.name,
            category=self.category,
            status=Status.OK,
            summary=f"PATH length OK ({_measured(lengths)})",
        )
