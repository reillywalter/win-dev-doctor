"""Check that the Scala runner or sbt is on PATH."""

from __future__ import annotations

import shutil

from win_dev_doctor.models import BaseCheck, CheckResult, Status

# Only PATH is checked: `scala -version` and `sbt --version` start a JVM (and sbt can start a
# server or download itself on the first run), which is too slow and has side effects for a scan.
_CLIS = ("scala", "sbt")


class ScalaSbtCheck(BaseCheck):
    id = "scala"
    name = "Scala / sbt"
    category = "toolchain"
    description = "Check whether scala or sbt is on PATH."
    order = 66

    def run(self) -> CheckResult:
        found = {cli: path for cli in _CLIS if (path := shutil.which(cli))}

        if not found:
            return CheckResult(
                check_id=self.id,
                name=self.name,
                category=self.category,
                status=Status.INFO,
                summary="scala and sbt are not installed or not on PATH (skipped)",
                fix_hint=(
                    "Install Scala and sbt with Coursier (`cs setup`, https://get-coursier.io/) "
                    "if you build Scala projects."
                ),
            )

        details = [f"{cli}: {path}" for cli, path in found.items()]
        return CheckResult(
            check_id=self.id,
            name=self.name,
            category=self.category,
            status=Status.OK,
            summary=f"Scala tooling on PATH ({', '.join(found)})",
            details=details,
        )
