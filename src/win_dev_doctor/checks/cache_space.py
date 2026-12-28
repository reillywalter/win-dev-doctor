"""Check space on volumes holding Windows package manager caches."""

from __future__ import annotations

import os
import shutil
import sys
from pathlib import Path

from win_dev_doctor.checks.caches import format_bytes
from win_dev_doctor.models import BaseCheck, CheckResult, Status

MIN_FREE_BYTES = 2 * 1024**3


def _cache_paths() -> dict[str, Path]:
    local = Path(os.getenv("LOCALAPPDATA") or Path.home() / "AppData" / "Local")
    temp = Path(os.getenv("TEMP") or os.getenv("TMP") or local / "Temp")
    scoop = Path(os.getenv("SCOOP") or Path.home() / "scoop")
    return {
        "winget": temp / "WinGet",
        "scoop": Path(os.getenv("SCOOP_CACHE") or scoop / "cache"),
        "uv": Path(os.getenv("UV_CACHE_DIR") or local / "uv" / "cache"),
    }


class CacheSpaceCheck(BaseCheck):
    id = "cache-space"
    name = "Package Cache Free Space"
    category = "disk"
    description = "Warn when winget, Scoop, or uv cache folders have less than 2 GB of free disk space."
    order = 73

    def run(self) -> CheckResult:
        result = CheckResult(self.id, self.name, self.category, Status.INFO, "Skipped (Windows-only)")
        if sys.platform != "win32":
            return result

        low = []
        unreadable = False
        for name, path in _cache_paths().items():
            try:
                if not path.is_dir():
                    continue
                # Query the directory itself so junctions and mounted volumes resolve correctly.
                free = shutil.disk_usage(path).free
            except (FileNotFoundError, NotADirectoryError):
                continue
            except OSError as exc:
                unreadable = True
                result.details.append(f"{name}: could not read free space at {path} ({exc})")
                continue
            result.details.append(f"{name}: {format_bytes(free)} free at {path}")
            if free < MIN_FREE_BYTES:
                low.append(name)

        if low:
            result.status = Status.WARN
            result.summary = f"Less than 2 GB free for: {', '.join(low)}"
            result.fix_hint = "Free space on the listed drives or move the affected caches to a larger drive."
        elif unreadable:
            result.summary = "Could not check free space for every cache"
        elif result.details:
            result.status = Status.OK
            result.summary = "At least 2 GB free for each detected cache"
        else:
            result.summary = "No winget, Scoop, or uv cache directories found"
        return result
