#!/usr/bin/env python3
"""Generate the built-in check reference from the live registry metadata."""

from __future__ import annotations

import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from win_dev_doctor.registry import discover_checks  # noqa: E402

# A couple of older checks predate the descriptive metadata used by the rest.
DESCRIPTION_OVERRIDES = {
    "app-aliases": (
        "Check whether the WindowsApps Python execution alias shadows the real python.exe "
        "on PATH."
    ),
    "power-plan": (
        "Read the active Windows power plan and warn when Power Saver may throttle builds."
    ),
}


def builtin_checks():
    """Return built-in checks only, including checks normally marked deep."""
    return [
        check
        for check in discover_checks(include_deep=True)
        if check.__class__.__module__.startswith("win_dev_doctor.checks.")
    ]


def _cell(value: str) -> str:
    return " ".join(value.split()).replace("|", "\\|")


def check_description(check) -> str:
    """Return the documented description, with a fallback for older checks."""
    description = DESCRIPTION_OVERRIDES.get(check.id, "").strip() or check.description.strip()
    return description or "Run the targeted check to see its current diagnostic and any available fix hint."


def render_reference() -> str:
    """Render the check index and guidance without running machine-specific checks."""
    checks_by_category = defaultdict(list)
    for check in builtin_checks():
        checks_by_category[check.category].append(check)

    lines = [
        "# Built-in checks reference",
        "",
        (
            "This reference is generated from the built-in check registry. It includes checks "
            "marked as deep; it does not run checks or inspect your machine."
        ),
        "",
        (
            "Regenerate it after changing check metadata with "
            "`uv run python scripts/generate_checks_reference.py`."
        ),
        "",
        "## Find and run a check",
        "",
        (
            "Use `wdd list` to browse available checks. To diagnose one check and see its details "
            "and current fix hint, run `wdd check --only <id> --verbose`, for example "
            "`wdd check --only sqlite3 --verbose`."
        ),
        "",
        (
            "The descriptions below come from each check's registry metadata. A check's suggested "
            "fix can depend on the machine and the exact finding, so use the `details` and "
            "`fix_hint` shown by the targeted run rather than applying a generic change."
        ),
        "",
        "## Status meanings",
        "",
        "| Status | Meaning | Typical next step |",
        "| --- | --- | --- |",
        "| `OK` | The check found the condition it considers healthy. | No change is usually needed. |",
        (
            "| `INFO` | Informational result, often an optional tool or platform-specific check being "
            "skipped. | Read the message; install or configure an optional tool only if you need it. |"
        ),
        (
            "| `WARN` | A possible issue or degraded configuration was found. | Review `details` and "
            "apply the displayed `fix_hint` if it fits your setup. |"
        ),
        (
            "| `FAIL` | A required check could not run or found a condition needing attention. | Use the "
            "displayed `fix_hint`, then rerun the targeted check. |"
        ),
        "",
        (
            "`wdd check --strict` also treats warnings as a failing result. Check-specific fix "
            "hints are emitted by the check at runtime because they can depend on the current finding."
        ),
        "",
    ]

    for category in sorted(checks_by_category):
        lines.extend(
            [
                f"## {category.replace('-', ' ').title()}",
                "",
                "| ID | Check | What it inspects |",
                "| --- | --- | --- |",
            ]
        )
        for check in checks_by_category[category]:
            description = check_description(check)
            lines.append(f"| `{_cell(check.id)}` | {_cell(check.name)} | {_cell(description)} |")
        lines.append("")

    return "\n".join(lines).rstrip() + "\n"


def main() -> None:
    destination = ROOT / "docs" / "CHECKS.md"
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(render_reference(), encoding="utf-8")
    print(f"Wrote {destination.relative_to(ROOT)} ({len(builtin_checks())} built-in checks)")


if __name__ == "__main__":
    main()
