"""Detect bloated dependency and build directories in the current workspace."""

from __future__ import annotations

import os
import stat
from pathlib import Path

from win_dev_doctor.checks.caches import _is_link_like, directory_size, format_bytes
from win_dev_doctor.models import BaseCheck, CheckResult, Status

DEPENDENCY_DIR_NAMES: frozenset[str] = frozenset(
    {
        "node_modules",
        ".venv",
        "venv",
        "target",
        ".next",
        ".nuxt",
        ".tox",
        "dist",
        "build",
    }
)
SKIP_DIR_NAMES: frozenset[str] = frozenset({".git", ".hg", ".svn"})
MAX_SCAN_DEPTH = 3
WARN_SINGLE_BYTES = 1 * 1024**3
WARN_TOTAL_BYTES = 2 * 1024**3
MAX_DETAIL_ITEMS = 15


def find_workspace_dep_dirs(root: Path, *, max_depth: int = MAX_SCAN_DEPTH) -> list[tuple[Path, int]]:
    """Locate dependency/build directories under ``root`` and measure each size.

    Does not follow symlinks or Windows junctions and does not descend into
    matched dependency directories (avoiding double-counting nested packages).
    """
    found: list[tuple[Path, int]] = []
    stack: list[tuple[Path, int]] = [(root, 0)]

    while stack:
        current, depth = stack.pop()
        try:
            with os.scandir(current) as it:
                for entry in it:
                    try:
                        st = entry.stat(follow_symlinks=False)
                    except OSError:
                        continue
                    if _is_link_like(st) or not stat.S_ISDIR(st.st_mode):
                        continue
                    if entry.name in SKIP_DIR_NAMES:
                        continue
                    entry_path = Path(entry.path)
                    if entry.name in DEPENDENCY_DIR_NAMES:
                        found.append((entry_path, directory_size(entry_path)))
                    elif depth < max_depth:
                        stack.append((entry_path, depth + 1))
        except OSError:
            continue

    found.sort(key=lambda item: (-item[1], str(item[0])))
    return found


class WorkspaceDepsCheck(BaseCheck):
    id = "workspace-deps"
    name = "Workspace Dependencies Bloat"
    category = "disk"
    description = (
        "Detect bloated node_modules, .venv, target, and build directories in the current workspace."
    )
    order = 73
    slow = True

    def run(self) -> CheckResult:
        root = Path.cwd()
        found = find_workspace_dep_dirs(root)
        if not found:
            return CheckResult(
                check_id=self.id,
                name=self.name,
                category=self.category,
                status=Status.INFO,
                summary="No dependency or build directories found in current workspace",
            )

        total_bytes = sum(size for _, size in found)
        bloated = [item for item in found if item[1] >= WARN_SINGLE_BYTES]

        details: list[str] = []
        for path, size in found[:MAX_DETAIL_ITEMS]:
            try:
                rel = path.relative_to(root)
            except ValueError:
                rel = path
            details.append(f"{rel}: {format_bytes(size)}")
        if len(found) > MAX_DETAIL_ITEMS:
            details.append(f"... and {len(found) - MAX_DETAIL_ITEMS} more directory(ies)")

        count = len(found)
        total_text = format_bytes(total_bytes)

        if total_bytes >= WARN_TOTAL_BYTES or bloated:
            return CheckResult(
                check_id=self.id,
                name=self.name,
                category=self.category,
                status=Status.WARN,
                summary=f"{total_text} across {count} workspace dependency/build directory(ies)",
                details=details,
                fix_hint=(
                    "Remove stale build/dependency folders (e.g. `cargo clean`, delete old "
                    "`node_modules` / `.venv`, or prune unused monorepo packages)."
                ),
            )

        return CheckResult(
            check_id=self.id,
            name=self.name,
            category=self.category,
            status=Status.OK,
            summary=f"{total_text} across {count} workspace dependency/build directory(ies)",
            details=details,
        )
