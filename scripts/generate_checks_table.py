#!/usr/bin/env python3
"""Generate the README check table without executing the checks."""

from __future__ import annotations

import argparse
import sys

from generate_checks_reference import ROOT, _cell, builtin_checks, check_description

START = "<!-- BEGIN GENERATED CHECKS -->"
END = "<!-- END GENERATED CHECKS -->"


def render_table() -> str:
    lines = ["| ID | Category | What it checks |", "|---|---|---|"]
    for check in builtin_checks():
        lines.append(f"| `{_cell(check.id)}` | {_cell(check.category)} | {_cell(check_description(check))} |")
    return "\n".join(lines)


def update_readme(text: str) -> str:
    if text.count(START) != 1 or text.count(END) != 1 or text.index(START) > text.index(END):
        raise ValueError("README must have exactly one correctly ordered pair of check table markers")
    start = text.index(START) + len(START)
    end = text.index(END)
    return text[:start] + "\n" + render_table() + "\n" + text[end:]


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="Check freshness without writing README.md")
    args = parser.parse_args()
    readme = ROOT / "README.md"
    original = readme.read_text(encoding="utf-8")
    try:
        updated = update_readme(original)
    except ValueError as exc:
        print(exc, file=sys.stderr)
        return 1
    if updated != original:
        if args.check:
            print("README.md check table is stale; run scripts/generate_checks_table.py", file=sys.stderr)
            return 1
        readme.write_text(updated, encoding="utf-8")
        print("Updated README.md check table")
    else:
        print("README.md check table is up to date")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
