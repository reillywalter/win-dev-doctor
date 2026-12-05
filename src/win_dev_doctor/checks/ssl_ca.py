"""Check custom certificate-authority bundles used behind corporate proxies."""

from __future__ import annotations

import os
from pathlib import Path

from win_dev_doctor.models import BaseCheck, CheckResult, Status

CA_ENV_VARS = ("SSL_CERT_FILE", "REQUESTS_CA_BUNDLE", "NODE_EXTRA_CA_CERTS", "PIP_CERT")


def inspect_ca_bundles(environ: dict[str, str] | None = None) -> tuple[list[str], list[str]]:
    """Return (missing path warnings, configured valid paths)."""
    env = os.environ if environ is None else environ
    missing: list[str] = []
    valid: list[str] = []

    for name in CA_ENV_VARS:
        value = env.get(name, "").strip()
        if not value:
            continue
        path = Path(value).expanduser()
        if path.is_file():
            valid.append(f"{name}={value}")
        else:
            missing.append(f"{name} points to a missing CA file: {value}")

    return missing, valid


class SslCaCheck(BaseCheck):
    id = "ssl-ca"
    name = "Custom SSL CA Bundles"
    category = "environment"
    description = "Verify SSL_CERT_FILE, REQUESTS_CA_BUNDLE, NODE_EXTRA_CA_CERTS, and PIP_CERT paths."
    order = 16

    def run(self) -> CheckResult:
        missing, valid = inspect_ca_bundles()
        if missing:
            return CheckResult(
                check_id=self.id,
                name=self.name,
                category=self.category,
                status=Status.WARN,
                summary=f"{len(missing)} custom CA bundle path(s) do not exist",
                details=missing + valid,
                fix_hint="Point each CA environment variable to an existing PEM file or unset it.",
            )

        if valid:
            return CheckResult(
                check_id=self.id,
                name=self.name,
                category=self.category,
                status=Status.OK,
                summary=f"{len(valid)} custom CA bundle path(s) valid",
                details=valid,
            )

        return CheckResult(
            check_id=self.id,
            name=self.name,
            category=self.category,
            status=Status.OK,
            summary="No custom CA bundle environment variables set",
        )
