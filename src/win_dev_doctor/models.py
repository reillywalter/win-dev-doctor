"""Core data models and base class for modular diagnostic checks."""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from enum import Enum


class Status(str, Enum):
    """Outcome severity for a diagnostic check."""

    OK = "ok"
    INFO = "info"
    WARN = "warn"
    FAIL = "fail"


@dataclass(slots=True)
class CheckResult:
    """Structured output returned by every check."""

    check_id: str
    name: str
    category: str
    status: Status
    summary: str
    details: list[str] = field(default_factory=list)
    fix_hint: str | None = None
    duration_ms: float | None = None

    def to_dict(self) -> dict[str, object]:
        result: dict[str, object] = {
            "id": self.check_id,
            "name": self.name,
            "category": self.category,
            "status": self.status.value,
            "summary": self.summary,
            "details": self.details,
            "fix_hint": self.fix_hint,
        }
        if self.duration_ms is not None:
            result["duration_ms"] = self.duration_ms
        return result


class BaseCheck(ABC):
    """Base interface for all diagnostic checks.

    Drop a subclass into `src/win_dev_doctor/checks/<your_check>.py` and it is
    auto-discovered by the registry — no central registration needed.
    """

    id: str = ""
    name: str = ""
    category: str = "general"
    description: str = ""
    order: int = 100
    deep: bool = False
    tags: tuple[str, ...] = ()

    @abstractmethod
    def run(self) -> CheckResult:
        """Execute the check and return a CheckResult."""
        raise NotImplementedError


_TAG_CHECK_IDS: dict[str, frozenset[str]] = {
    "python": frozenset({
        "python-env", "python-launcher", "pyenv", "py-packaging",
        "pip-config", "pipx", "uv", "ruff", "mypy", "pyright", "poetry", "conda", "torch-cuda",
    }),
    "node": frozenset({
        "node-managers", "fnm", "bun", "deno", "corepack", "js-globals", "biome",
    }),
    "docker": frozenset({
        "docker", "podman", "lazydocker", "vhdx-bloat",
    }),
    "kubernetes": frozenset({
        "kubectl", "helm", "kind", "minikube", "k9s", "kustomize",
    }),
    "wsl": frozenset({
        "wsl", "wslconfig", "vhdx-bloat",
    }),
    "security": frozenset({
        "dotfiles-secrets", "repo-hygiene", "ssh", "ssh-config", "git-signing",
        "git-cred", "defender", "ssl-ca", "mkcert", "age", "sops",
    }),
    "git": frozenset({
        "git", "git-config", "git-cred", "git-defaults", "git-lfs",
        "git-signing", "gitignore-global", "gh", "lazygit", "delta",
    }),
    "rust": frozenset({"rust", "cargo", "sccache"}),
    "go": frozenset({"go", "golang", "gomodcache"}),
    "java": frozenset({"java", "java-env", "java-android", "jvm-build", "kotlin", "scala"}),
    "dotnet": frozenset({"dotnet", "nuget"}),
}


def check_tags(check: BaseCheck) -> frozenset[str]:
    """Return normalized tags for a check (explicit tags, category, and ecosystem tags)."""
    resolved = {t.strip().lower() for t in check.tags if t.strip()}
    if check.category.strip():
        resolved.add(check.category.strip().lower())
    cid = check.id.strip().lower()
    for tag_name, ids in _TAG_CHECK_IDS.items():
        if cid in ids:
            resolved.add(tag_name)
    return frozenset(resolved)
