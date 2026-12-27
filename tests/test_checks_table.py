from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "generate_checks_table.py"
sys.path.insert(0, str(SCRIPT.parent))
try:
    from generate_checks_reference import builtin_checks
    from generate_checks_table import END, START, update_readme
finally:
    sys.path.remove(str(SCRIPT.parent))


def test_checked_in_readme_matches_registry() -> None:
    result = subprocess.run(
        [sys.executable, str(SCRIPT), "--check"],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 0, result.stderr


def test_table_includes_each_builtin_check_once() -> None:
    content = (ROOT / "README.md").read_text(encoding="utf-8")
    generated = content.split(START)[1].split(END)[0]
    ids = re.findall(r"^\| `([^`]+)` \|", generated, re.MULTILINE)
    checks = builtin_checks()
    assert ids == [check.id for check in checks]
    assert any(check.deep for check in checks)


def test_update_preserves_text_outside_markers_and_is_idempotent() -> None:
    original = f"preamble\n{START}\nstale\n{END}\nfooter\n"
    updated = update_readme(original)
    assert updated.startswith(f"preamble\n{START}\n| ID | Category | What it checks |")
    assert updated.endswith(f"\n{END}\nfooter\n")
    assert "\nstale\n" not in updated
    assert update_readme(updated) == updated


@pytest.mark.parametrize("text", [START, END, END + START, START + START + END])
def test_bad_markers_cannot_overwrite_document(text: str) -> None:
    with pytest.raises(ValueError, match="markers"):
        update_readme(text)
