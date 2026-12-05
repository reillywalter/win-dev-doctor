"""Tests for custom SSL CA bundle diagnostics."""

from __future__ import annotations

from pathlib import Path

import pytest

from win_dev_doctor.checks import ssl_ca
from win_dev_doctor.models import Status


def test_no_ca_variables_is_clean() -> None:
    missing, valid = ssl_ca.inspect_ca_bundles({})
    assert missing == []
    assert valid == []


@pytest.mark.parametrize("name", ssl_ca.CA_ENV_VARS)
def test_each_supported_ca_variable_accepts_an_existing_file(tmp_path: Path, name: str) -> None:
    bundle = tmp_path / "corp-ca.pem"
    bundle.write_text("certificate", encoding="utf-8")

    missing, valid = ssl_ca.inspect_ca_bundles({name: str(bundle)})

    assert missing == []
    assert valid == [f"{name}={bundle}"]


@pytest.mark.parametrize("name", ssl_ca.CA_ENV_VARS)
def test_missing_ca_file_is_a_warning(tmp_path: Path, name: str) -> None:
    missing_path = tmp_path / "missing-ca.pem"

    missing, valid = ssl_ca.inspect_ca_bundles({name: str(missing_path)})

    assert valid == []
    assert missing == [f"{name} points to a missing CA file: {missing_path}"]


def test_check_warns_and_keeps_valid_configuration_in_details(
    tmp_path: Path, monkeypatch
) -> None:
    bundle = tmp_path / "valid.pem"
    bundle.write_text("certificate", encoding="utf-8")
    monkeypatch.setenv("REQUESTS_CA_BUNDLE", str(bundle))
    monkeypatch.setenv("NODE_EXTRA_CA_CERTS", str(tmp_path / "missing.pem"))
    for name in ("SSL_CERT_FILE", "PIP_CERT"):
        monkeypatch.delenv(name, raising=False)

    result = ssl_ca.SslCaCheck().run()

    assert result.status is Status.WARN
    assert result.summary == "1 custom CA bundle path(s) do not exist"
    assert any("NODE_EXTRA_CA_CERTS" in item for item in result.details)
    assert f"REQUESTS_CA_BUNDLE={bundle}" in result.details
    assert result.fix_hint


def test_check_is_discovered() -> None:
    from win_dev_doctor.registry import discover_checks

    assert "ssl-ca" in {check.id for check in discover_checks()}
