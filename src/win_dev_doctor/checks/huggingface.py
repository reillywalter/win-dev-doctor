"""Check Hugging Face CLI availability and default cache size."""

from pathlib import Path

from win_dev_doctor.checks.caches import _is_link_like, directory_size, format_bytes
from win_dev_doctor.models import BaseCheck, CheckResult, Status
from win_dev_doctor.tool_lookup import which_tool


class HuggingFaceCheck(BaseCheck):
    id = "huggingface"
    name = "Hugging Face CLI"
    category = "ai"
    description = "Look for hf or huggingface-cli on PATH and measure the default Hugging Face cache."

    def run(self) -> CheckResult:
        for command in ("hf", "huggingface-cli"):
            if which_tool(command):
                status, summary = Status.OK, f"{command} found on PATH"
                break
        else:
            status, summary = Status.INFO, "Neither hf nor huggingface-cli found on PATH"

        result = CheckResult(self.id, self.name, self.category, status, summary)
        cache = Path.home() / ".cache" / "huggingface"
        try:
            if cache.is_dir() and not _is_link_like(cache.lstat()):
                result.details.append(f"~/.cache/huggingface: {format_bytes(directory_size(cache))}")
        except OSError:
            result.details.append("Could not read the default Hugging Face cache")
        return result
