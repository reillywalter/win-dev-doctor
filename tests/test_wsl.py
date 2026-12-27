"""`wsl --list` probing: bounded, side-effect free, and localized-output aware."""

from __future__ import annotations

import subprocess

import pytest

from win_dev_doctor.checks import wsl
from win_dev_doctor.proc_timeout import BoundedResult


class Completed:
    def __init__(self, returncode: int = 0, stdout: bytes = b"") -> None:
        self.returncode = returncode
        self.stdout = stdout


@pytest.fixture
def fake_wsl(monkeypatch):
    """Pretend wsl.exe exists and record the argv/timeout every call uses."""
    calls: list[tuple[list[str], float]] = []
    monkeypatch.setattr(wsl.shutil, "which", lambda name: "wsl.exe" if name.startswith("wsl") else None)

    def install(result):
        def fake_run(argv, **kwargs):
            calls.append((list(argv), kwargs.get("timeout")))
            if isinstance(result, Exception):
                raise result
            return result

        monkeypatch.setattr(wsl.subprocess, "run", fake_run)

    return calls, install


def test_probe_lists_distros_without_touching_a_distro(fake_wsl) -> None:
    calls, install = fake_wsl
    install(Completed(stdout=b"Ubuntu-24.04\r\nDebian\r\n"))

    probe = wsl.probe_wsl()

    assert probe.status == "ready"
    assert probe.distros == ("Ubuntu-24.04", "Debian")
    (argv, timeout), = calls
    assert argv == ["wsl.exe", "--list", "--quiet"]
    assert timeout == wsl._WSL_LIST_TIMEOUT
    # A stopped distro must not be started just to answer a health check.
    assert "--distribution" not in argv and "-d" not in argv
    assert all("Ubuntu" not in arg for arg in argv)


def test_probe_reports_timeouts(fake_wsl) -> None:
    calls, install = fake_wsl
    install(subprocess.TimeoutExpired(cmd="wsl.exe", timeout=wsl._WSL_LIST_TIMEOUT))

    probe = wsl.probe_wsl()

    assert probe.status == "timeout"
    assert probe.distros == ()
    (argv, timeout), = calls
    assert argv == ["wsl.exe", "--list", "--quiet"]
    assert timeout == wsl._WSL_LIST_TIMEOUT


def test_probe_treats_english_no_distro_sentence_as_empty(fake_wsl) -> None:
    calls, install = fake_wsl
    install(Completed(stdout=b"Windows Subsystem for Linux has no installed distributions.\r\n"))

    probe = wsl.probe_wsl()

    assert probe.status == "empty"
    assert probe.distros == ()


@pytest.mark.parametrize(
    "sentence",
    [
        "没有安装任何适用于 Linux 的 Windows 子系统发行版。",
        "Für Windows Subsystem for Linux sind keine Distributionen installiert.",
        "WSL: aucune distribution n'est installée.",
        "Нет установленных дистрибутивов.",
        "No distributions.",
    ],
)
def test_probe_ignores_localized_no_distro_sentences(fake_wsl, sentence: str) -> None:
    calls, install = fake_wsl
    install(Completed(stdout=sentence.encode("utf-8") + b"\n"))

    probe = wsl.probe_wsl()

    assert probe.status == "empty"


def test_probe_accepts_utf16_output_from_wsl(fake_wsl) -> None:
    calls, install = fake_wsl
    payload = "Ubuntu-22.04\r\nkali-linux\r\n".encode("utf-16")

    install(Completed(stdout=payload))

    probe = wsl.probe_wsl()

    assert probe.distros == ("Ubuntu-22.04", "kali-linux")


def test_probe_treats_failed_list_as_empty(fake_wsl) -> None:
    calls, install = fake_wsl
    install(Completed(returncode=1, stdout=b""))

    assert wsl.probe_wsl().status == "empty"


def test_probe_reports_os_errors(fake_wsl) -> None:
    calls, install = fake_wsl
    install(OSError("wslservice not running"))

    assert wsl.probe_wsl().status == "error"


def test_probe_returns_missing_when_wsl_is_absent(monkeypatch) -> None:
    monkeypatch.setattr(wsl.shutil, "which", lambda name: None)

    assert wsl.probe_wsl().status == "missing"
    assert wsl.list_wsl_distros() is None


def test_check_warns_when_wsl_list_times_out(fake_wsl, monkeypatch) -> None:
    calls, install = fake_wsl
    install(subprocess.TimeoutExpired(cmd="wsl.exe", timeout=wsl._WSL_LIST_TIMEOUT))
    monkeypatch.setattr(wsl.sys, "platform", "win32")

    result = wsl.WslCheck().run()

    assert result.status.value == "warn"
    assert "did not answer" in result.summary
    assert "10s" in result.summary


def test_check_reports_missing_distros_instead_of_a_fake_name(fake_wsl, monkeypatch) -> None:
    calls, install = fake_wsl
    install(Completed(stdout="没有安装任何适用于 Linux 的 Windows 子系统发行版。\n".encode()))
    monkeypatch.setattr(wsl.sys, "platform", "win32")

    result = wsl.WslCheck().run()

    assert result.status.value == "info"
    assert result.summary == "WSL present, but no Linux distros installed"


def test_check_lists_real_distros(fake_wsl, monkeypatch) -> None:
    monkeypatch.setattr(wsl, "wsl_feature_details", lambda: pytest.fail("unexpected probe"))
    calls, install = fake_wsl
    install(Completed(stdout=b"Ubuntu-24.04\nDebian\nAlpine\n"))
    monkeypatch.setattr(wsl.sys, "platform", "win32")

    result = wsl.WslCheck().run()

    assert result.status.value == "ok"
    assert "3 distro(s): Ubuntu-24.04, Debian, Alpine" in result.summary
    assert result.details == ["Ubuntu-24.04", "Debian", "Alpine"]


def test_check_skips_on_non_windows(monkeypatch) -> None:
    monkeypatch.setattr(wsl.sys, "platform", "linux")

    assert wsl.WslCheck().run().summary == "Skipped (Windows-only)"


@pytest.mark.parametrize("status", ["empty", "error", "timeout"])
def test_wsl_failure_includes_optional_features(monkeypatch, status) -> None:
    monkeypatch.setattr(wsl.sys, "platform", "win32")
    monkeypatch.setattr(wsl, "probe_wsl", lambda: wsl.WslProbe(status))
    monkeypatch.setattr(wsl.shutil, "which", lambda name: name)

    def query(cmd, *, timeout):
        assert cmd[:4] == ["powershell.exe", "-NoProfile", "-NonInteractive", "-Command"]
        assert 0 < timeout <= 5
        assert "Get-CimInstance Win32_OptionalFeature" in cmd[-1]
        assert "VirtualMachinePlatform" in cmd[-1]
        assert "Microsoft-Windows-Subsystem-Linux" in cmd[-1]
        return BoundedResult(
            "Microsoft-Windows-Subsystem-Linux=2\nVirtualMachinePlatform=1\nother=3\n", "", 0
        )

    monkeypatch.setattr(wsl, "run_bounded", query)
    assert wsl.WslCheck().run().details == [
        "Windows feature VirtualMachinePlatform: enabled",
        "Windows feature Microsoft-Windows-Subsystem-Linux: disabled",
    ]


@pytest.mark.parametrize("result", [
    BoundedResult("VirtualMachinePlatform=2", "access denied", 1),
    BoundedResult("", "", None, timed_out=True),
    BoundedResult("unexpected output", "", 0),
])
def test_feature_probe_ignores_unreliable_results(monkeypatch, result) -> None:
    monkeypatch.setattr(wsl.sys, "platform", "win32")
    monkeypatch.setattr(wsl.shutil, "which", lambda name: name)
    monkeypatch.setattr(wsl, "run_bounded", lambda *a, **kw: result)
    assert wsl.wsl_feature_details() == []


def test_feature_probe_skips_non_windows(monkeypatch) -> None:
    monkeypatch.setattr(wsl.sys, "platform", "linux")
    monkeypatch.setattr(wsl.shutil, "which", lambda name: pytest.fail("unexpected lookup"))
    assert wsl.wsl_feature_details() == []
