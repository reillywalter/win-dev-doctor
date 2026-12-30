"""Report Windows video adapters and local inference runtime files."""

from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

from win_dev_doctor.models import BaseCheck, CheckResult, Status


def _adapters(system: Path) -> list[str]:
    command = (
        "[Console]::OutputEncoding = [System.Text.Encoding]::UTF8; "
        "Get-CimInstance Win32_VideoController -ErrorAction Stop | "
        "Select-Object Name, DriverVersion | ConvertTo-Json -Compress"
    )
    try:
        proc = subprocess.run(
            [
                str(system / "WindowsPowerShell/v1.0/powershell.exe"),
                "-NoProfile",
                "-NonInteractive",
                "-Command",
                command,
            ],
            capture_output=True,
            timeout=5,
            check=True,
        )
        rows = json.loads(proc.stdout or b"[]")
    except (OSError, subprocess.SubprocessError, ValueError):
        return []
    if isinstance(rows, dict):
        rows = [rows]
    if not isinstance(rows, list):
        return []
    return [
        f"{row['Name']} (driver {row.get('DriverVersion') or 'unknown'})"
        for row in rows
        if isinstance(row, dict) and row.get("Name")
    ]


def _runtimes(system: Path) -> list[str]:
    hip_dirs = [system]
    if hip := os.environ.get("HIP_PATH"):
        hip_dirs.append(Path(hip) / "bin")
    return [
        name
        for name, present in (
            ("CUDA driver", (system / "nvcuda.dll").is_file()),
            ("ROCm/HIP", any(p.is_file() for folder in hip_dirs for p in folder.glob("amdhip64*.dll"))),
            ("DirectML", (system / "DirectML.dll").is_file()),
            ("Vulkan loader", (system / "vulkan-1.dll").is_file()),
        )
        if present
    ]


class GpuCheck(BaseCheck):
    id = "gpu"
    name = "GPU and local AI runtimes"
    category = "ai"
    description = "Report Windows GPU models, drivers and CUDA, ROCm/HIP, DirectML and Vulkan runtime files."
    order = 39

    def run(self) -> CheckResult:
        if sys.platform != "win32":
            return CheckResult(self.id, self.name, self.category, Status.INFO, "Skipped (Windows-only)")

        system = Path(os.environ.get("SYSTEMROOT", r"C:\Windows")) / "System32"
        adapters = _adapters(system)
        runtimes = ", ".join(_runtimes(system)) or "none detected"
        return CheckResult(
            self.id,
            self.name,
            self.category,
            Status.INFO,
            f"{'; '.join(adapters) or 'GPU information unavailable'}. Runtime files: {runtimes}",
            details=["File detection only. Verify hardware acceleration in your inference application."],
        )
