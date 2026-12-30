import subprocess
from unittest.mock import Mock

import pytest

from win_dev_doctor.checks import gpu
from win_dev_doctor.models import Status


@pytest.fixture
def system(monkeypatch, tmp_path):
    monkeypatch.setattr(gpu.sys, "platform", "win32")
    monkeypatch.setenv("SYSTEMROOT", str(tmp_path))
    monkeypatch.delenv("HIP_PATH", raising=False)
    folder = tmp_path / "System32"
    folder.mkdir()
    return folder


def test_single_adapter_and_runtime_files(system, monkeypatch):
    for name in ("nvcuda.dll", "DirectML.dll", "vulkan-1.dll"):
        (system / name).touch()
    hip = system.parent / "HIP SDK"
    (hip / "bin").mkdir(parents=True)
    (hip / "bin" / "amdhip64_6.dll").touch()
    monkeypatch.setenv("HIP_PATH", str(hip))
    run = Mock(return_value=Mock(stdout=b'{"Name":"Example GPU","DriverVersion":"1.2"}'))
    monkeypatch.setattr(gpu.subprocess, "run", run)

    result = gpu.GpuCheck().run()

    assert result.status == Status.INFO
    assert "Example GPU (driver 1.2)" in result.summary
    assert "CUDA driver, ROCm/HIP, DirectML, Vulkan loader" in result.summary
    assert run.call_args.kwargs["timeout"] == 5


def test_multiple_adapters_without_runtimes(system, monkeypatch):
    output = b'[{"Name":"Integrated"},{"Name":"Discrete","DriverVersion":"2"}]'
    monkeypatch.setattr(gpu.subprocess, "run", Mock(return_value=Mock(stdout=output)))
    result = gpu.GpuCheck().run()
    assert "Integrated (driver unknown); Discrete (driver 2)" in result.summary
    assert "none detected" in result.summary


@pytest.mark.parametrize("response", [OSError(), subprocess.TimeoutExpired("ps", 5), Mock(stdout=b"bad")])
def test_runtime_detection_survives_adapter_query_failure(system, monkeypatch, response):
    (system / "DirectML.dll").touch()
    monkeypatch.setattr(gpu.subprocess, "run", Mock(side_effect=[response]))
    result = gpu.GpuCheck().run()
    assert "GPU information unavailable" in result.summary
    assert "DirectML" in result.summary


def test_skip_outside_windows(monkeypatch):
    monkeypatch.setattr(gpu.sys, "platform", "linux")
    run = Mock()
    monkeypatch.setattr(gpu.subprocess, "run", run)
    assert "Skipped" in gpu.GpuCheck().run().summary
    run.assert_not_called()
