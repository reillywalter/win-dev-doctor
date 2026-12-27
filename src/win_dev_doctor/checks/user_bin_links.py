"""Detect broken symlinks and zero-byte shims in user developer bin directories."""

from __future__ import annotations

import os
import stat
from pathlib import Path

from win_dev_doctor.models import BaseCheck, CheckResult, Status

MAX_DETAIL_ITEMS = 20


def _candidate_user_bin_dirs() -> list[tuple[str, Path]]:
    home = Path.home()
    cargo_home = os.environ.get("CARGO_HOME", "").strip()
    cargo_bin = Path(cargo_home) / "bin" if cargo_home else home / ".cargo" / "bin"

    appdata = os.environ.get("APPDATA", "").strip()
    npm_bin = Path(appdata) / "npm" if appdata else home / "AppData" / "Roaming" / "npm"

    candidates: list[tuple[str, Path]] = [
        ("~/.local/bin", home / ".local" / "bin"),
        ("~/go/bin", home / "go" / "bin"),
        ("%CARGO_HOME%/bin", cargo_bin),
        ("%APPDATA%/npm", npm_bin),
    ]

    gobin = os.environ.get("GOBIN", "").strip()
    if gobin:
        candidates.append(("%GOBIN%", Path(gobin)))

    seen: set[Path] = set()
    unique: list[tuple[str, Path]] = []
    for label, path in candidates:
        try:
            key = path.resolve()
        except OSError:
            key = path
        if key not in seen:
            seen.add(key)
            unique.append((label, path))
    return unique


def scan_bin_dir(directory: Path) -> tuple[list[str], list[str]]:
    """Return ``(broken_symlinks, zero_byte_shims)`` found directly inside ``directory``."""
    broken_links: list[str] = []
    zero_shims: list[str] = []
    try:
        with os.scandir(directory) as it:
            entries = sorted(it, key=lambda e: e.name.lower())
    except OSError:
        return broken_links, zero_shims

    for entry in entries:
        entry_path = Path(entry.path)
        try:
            if entry.is_symlink():
                if not entry_path.exists():
                    try:
                        target = os.readlink(entry_path)
                        broken_links.append(f"broken symlink: {entry_path} -> {target}")
                    except OSError:
                        broken_links.append(f"broken symlink: {entry_path}")
                continue

            if entry.name.startswith("."):
                continue
            st = entry.stat(follow_symlinks=False)
            if stat.S_ISREG(st.st_mode) and st.st_size == 0:
                zero_shims.append(f"zero-byte shim: {entry_path}")
        except OSError:
            continue

    return broken_links, zero_shims


class UserBinLinksCheck(BaseCheck):
    id = "user-bin-links"
    name = "User Dev Bin Links & Shims"
    category = "path"
    description = (
        "Scan user dev bin directories (~/.local/bin, ~/go/bin, CARGO_HOME/bin, APPDATA/npm) "
        "for broken symlinks or zero-byte shims."
    )
    order = 36

    def run(self) -> CheckResult:
        existing_dirs = [(label, path) for label, path in _candidate_user_bin_dirs() if path.is_dir()]
        if not existing_dirs:
            return CheckResult(
                check_id=self.id,
                name=self.name,
                category=self.category,
                status=Status.INFO,
                summary="No user dev bin directories found to scan",
            )

        broken_links: list[str] = []
        zero_shims: list[str] = []
        scanned_details: list[str] = []

        for label, directory in existing_dirs:
            links, shims = scan_bin_dir(directory)
            broken_links.extend(links)
            zero_shims.extend(shims)
            scanned_details.append(f"Scanned {label}: {directory}")

        issues = broken_links + zero_shims
        if issues:
            parts: list[str] = []
            if broken_links:
                parts.append(f"{len(broken_links)} broken symlink(s)")
            if zero_shims:
                parts.append(f"{len(zero_shims)} zero-byte shim(s)")

            details = issues[:MAX_DETAIL_ITEMS]
            if len(issues) > MAX_DETAIL_ITEMS:
                details.append(f"... and {len(issues) - MAX_DETAIL_ITEMS} more issue(s)")

            return CheckResult(
                check_id=self.id,
                name=self.name,
                category=self.category,
                status=Status.WARN,
                summary=f"Found {', '.join(parts)} across {len(existing_dirs)} user bin dir(s)",
                details=details,
                fix_hint=(
                    "Remove stale symlinks and zero-byte shims, or reinstall the owning CLI tool "
                    "(e.g. via pipx/uv, cargo, go install, or npm)."
                ),
            )

        return CheckResult(
            check_id=self.id,
            name=self.name,
            category=self.category,
            status=Status.OK,
            summary=f"No broken symlinks or zero-byte shims in {len(existing_dirs)} user bin dir(s)",
            details=scanned_details,
        )
