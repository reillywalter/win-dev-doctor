from __future__ import annotations

import runpy
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
_GENERATOR = runpy.run_path(str(ROOT / "scripts" / "generate_checks_reference.py"))
_builtin_checks = _GENERATOR["builtin_checks"]
_render_reference = _GENERATOR["render_reference"]


def test_checked_in_reference_matches_registry_metadata() -> None:
    reference = ROOT / "docs" / "CHECKS.md"

    assert reference.read_text(encoding="utf-8") == _render_reference()


def test_reference_lists_every_builtin_check_including_deep_checks() -> None:
    checks = _builtin_checks()
    content = _render_reference()

    for check in checks:
        assert f"| `{check.id}` |" in content

    assert any(check.deep for check in checks)
