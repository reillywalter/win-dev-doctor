"""Check Windows Terminal settings.json for valid JSON."""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path

from win_dev_doctor.models import BaseCheck, CheckResult, Status

SETTINGS_RELATIVE_PATH = (
    "Packages",
    "Microsoft.WindowsTerminal_8wekyb3d8bbwe",
    "LocalState",
    "settings.json",
)


def _font_face(profile: object) -> str:
    if not isinstance(profile, dict):
        return ""
    font = profile.get("font")
    face = font.get("face") if isinstance(font, dict) else None
    if not isinstance(face, str) or not face.strip():
        face = profile.get("fontFace")
    return face.strip() if isinstance(face, str) else ""


def _font_detail(settings: object) -> str:
    # Report only recognized font families, never arbitrary profile settings.
    settings = settings if isinstance(settings, dict) else {}
    profiles = settings.get("profiles")
    defaults = profiles.get("defaults") if isinstance(profiles, dict) else None
    entries = profiles.get("list") if isinstance(profiles, dict) else profiles
    selector = settings.get("defaultProfile")
    face = ""
    if isinstance(selector, str) and selector and isinstance(entries, list):
        for entry in entries:
            if not isinstance(entry, dict):
                continue
            guid = entry.get("guid")
            if selector == entry.get("name") or (
                isinstance(guid, str) and selector.casefold() == guid.casefold()
            ):
                face = _font_face(entry)
                break

    source = "Default profile" if face else "Profile defaults"
    face = face or _font_face(defaults)
    if not face:
        return "No explicit font found for the default profile or profile defaults."
    normalized = face.casefold()
    if "nerd font" in normalized or normalized.endswith((" nf", " nfm", " nfp")):
        return f"{source}: Nerd Font configured (installation not verified)."
    for family in ("Cascadia Mono", "Cascadia Code", "Consolas"):
        if normalized == family.casefold():
            return f"{source}: {family} configured. Use a Nerd Font if prompt icons are missing."
    return f"{source}: custom font configured, glyph coverage unknown."


class WindowsTerminalCheck(BaseCheck):
    id = "windows-terminal"
    name = "Windows Terminal Settings"
    category = "windows"
    description = "Validate Windows Terminal settings.json and inspect the default profile's font."
    order = 47

    def run(self) -> CheckResult:
        if sys.platform != "win32":
            return CheckResult(
                self.id,
                self.name,
                self.category,
                Status.INFO,
                "Windows Terminal check skipped on non-Windows.",
            )

        local_app_data = os.environ.get("LOCALAPPDATA")
        if not local_app_data:
            return CheckResult(
                self.id,
                self.name,
                self.category,
                Status.INFO,
                "Windows Terminal not installed.",
            )

        settings_path = Path(local_app_data, *SETTINGS_RELATIVE_PATH)
        if not settings_path.is_file():
            return CheckResult(
                self.id,
                self.name,
                self.category,
                Status.INFO,
                "Windows Terminal not installed.",
            )

        try:
            text = settings_path.read_text(encoding="utf-8-sig")
        except UnicodeDecodeError:
            # Notepad and older Terminal builds save settings.json as UTF-16 LE with a BOM.
            try:
                text = settings_path.read_text(encoding="utf-16")
            except (OSError, UnicodeDecodeError) as exc:
                return CheckResult(
                    self.id,
                    self.name,
                    self.category,
                    Status.FAIL,
                    f"Cannot read Windows Terminal settings.json at {settings_path}: {exc}",
                )
        try:
            settings = json.loads(text)
        except json.JSONDecodeError as exc:
            return CheckResult(
                self.id,
                self.name,
                self.category,
                Status.FAIL,
                f"Invalid Windows Terminal settings.json at {settings_path}: {exc}",
            )
        except OSError as exc:
            return CheckResult(
                self.id,
                self.name,
                self.category,
                Status.WARN,
                f"Could not read Windows Terminal settings.json at {settings_path}: {exc}",
            )

        return CheckResult(
            self.id,
            self.name,
            self.category,
            Status.OK,
            f"Windows Terminal settings.json is valid: {settings_path}",
            details=[_font_detail(settings)],
        )
