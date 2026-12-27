"""Tests for `wdd init --preset <name>` templates."""

from __future__ import annotations

import pytest
from typer.testing import CliRunner

from win_dev_doctor.cli import INIT_PRESETS, app
from win_dev_doctor.project_config import load_project_config
from win_dev_doctor.registry import discover_checks

runner = CliRunner()


@pytest.mark.parametrize("preset_name", sorted(INIT_PRESETS))
def test_init_preset_creates_valid_config(tmp_path, preset_name):
    target = tmp_path / ".wdd.toml"
    result = runner.invoke(app, ["init", "--preset", preset_name, "--output", str(target)])
    assert result.exit_code == 0, result.output
    assert target.exists()

    config = load_project_config(tmp_path)
    assert config.checks == INIT_PRESETS[preset_name]


def test_init_presets_only_reference_registered_check_ids():
    known_ids = {check.id for check in discover_checks()}
    for name, check_ids in INIT_PRESETS.items():
        unknown = [cid for cid in check_ids if cid not in known_ids]
        assert not unknown, f"Preset '{name}' references unknown check IDs: {unknown}"


def test_init_preset_case_insensitive(tmp_path):
    target = tmp_path / ".wdd.toml"
    result = runner.invoke(app, ["init", "--preset", "PYTHON", "-o", str(target)])
    assert result.exit_code == 0, result.output
    assert load_project_config(tmp_path).checks == INIT_PRESETS["python"]


def test_init_preset_rejects_unknown_name(tmp_path):
    target = tmp_path / ".wdd.toml"
    result = runner.invoke(app, ["init", "--preset", "cobol", "-o", str(target)])
    assert result.exit_code != 0
    assert "Unknown preset" in result.output
    assert not target.exists()
