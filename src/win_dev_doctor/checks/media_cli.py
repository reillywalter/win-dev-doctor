"""Check that the FFmpeg and ImageMagick media CLIs are on PATH."""

from __future__ import annotations

import shutil
import subprocess

from win_dev_doctor.models import BaseCheck, CheckResult, Status

_MEDIA_TOOLS = ("ffmpeg", "ffprobe", "magick")

_INSTALL_HINTS = {
    "ffmpeg": "`winget install Gyan.FFmpeg`",
    "ffprobe": "`winget install Gyan.FFmpeg`",
    "magick": "`winget install ImageMagick.ImageMagick`",
}


def _tool_version(binary: str) -> str | None:
    try:
        proc = subprocess.run(
            [binary, "-version"],
            capture_output=True,
            text=True,
            timeout=3,
            check=False,
        )
    except (OSError, subprocess.SubprocessError):
        return None
    if proc.returncode != 0:
        return None
    output = (proc.stdout or proc.stderr).strip()
    return output.splitlines()[0] if output else None


class MediaCliCheck(BaseCheck):
    id = "media-cli"
    name = "media-cli"
    category = "toolchain"
    description = "Check whether ffmpeg, ffprobe and magick are on PATH and report their versions."
    order = 49

    def run(self) -> CheckResult:
        found = {tool: shutil.which(tool) for tool in _MEDIA_TOOLS}
        missing = [tool for tool, path in found.items() if not path]

        if len(missing) == len(_MEDIA_TOOLS):
            return CheckResult(
                check_id=self.id,
                name=self.name,
                category=self.category,
                status=Status.INFO,
                summary="ffmpeg, ffprobe and magick are not installed or not on PATH (skipped)",
                fix_hint="If you work on video/image/AI pipelines, install them with "
                + ", ".join(_INSTALL_HINTS[tool] for tool in _MEDIA_TOOLS)
                + ".",
            )

        versions = {tool: _tool_version(tool) for tool in _MEDIA_TOOLS if tool not in missing}
        unreadable = [tool for tool, version in versions.items() if version is None]
        details = ", ".join(
            f"{tool} ({versions[tool]})" if versions[tool] else tool
            for tool in _MEDIA_TOOLS
            if tool not in missing
        )

        if missing:
            return CheckResult(
                check_id=self.id,
                name=self.name,
                category=self.category,
                status=Status.WARN,
                summary=f"Some media CLIs are missing ({', '.join(missing)}); found {details}",
                fix_hint="Install the missing tools with "
                + ", ".join(_INSTALL_HINTS[tool] for tool in missing)
                + ".",
            )

        if unreadable:
            return CheckResult(
                check_id=self.id,
                name=self.name,
                category=self.category,
                status=Status.WARN,
                summary=f"Media CLIs found ({details}) but the version of "
                f"{', '.join(unreadable)} could not be read",
                fix_hint="Run the tool with `-version` in a terminal to see the error, or reinstall it.",
            )

        return CheckResult(
            check_id=self.id,
            name=self.name,
            category=self.category,
            status=Status.OK,
            summary=f"Media CLIs installed ({details})",
        )
