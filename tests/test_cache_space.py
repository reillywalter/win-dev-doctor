"""Free space on package cache volumes."""

from types import SimpleNamespace
from unittest.mock import Mock, call

import pytest

from win_dev_doctor.checks import cache_space
from win_dev_doctor.models import Status


@pytest.fixture
def usage(tmp_path, monkeypatch):
    monkeypatch.setattr(cache_space.sys, "platform", "win32")
    for key in ("TEMP", "LOCALAPPDATA", "SCOOP"):
        monkeypatch.setenv(key, str(tmp_path))
    for key in ("UV_CACHE_DIR", "SCOOP_CACHE"):
        monkeypatch.delenv(key, raising=False)
    mock = Mock(return_value=SimpleNamespace(free=2 * 1024**3))
    monkeypatch.setattr(cache_space.shutil, "disk_usage", mock)
    return mock


def test_default_paths_at_threshold(tmp_path, usage):
    paths = [tmp_path / "WinGet", tmp_path / "cache", tmp_path / "uv" / "cache"]
    for path in paths:
        path.mkdir(parents=True)
    assert cache_space.CacheSpaceCheck().run().status is Status.OK
    usage.assert_has_calls([call(path) for path in paths], any_order=True)


def test_custom_locations_and_low_space(tmp_path, usage, monkeypatch):
    for key in ("UV_CACHE_DIR", "SCOOP_CACHE"):
        path = tmp_path / key
        path.mkdir()
        monkeypatch.setenv(key, str(path))
    usage.side_effect = lambda path: SimpleNamespace(free=2 * 1024**3 - int(path.name == "UV_CACHE_DIR"))
    result = cache_space.CacheSpaceCheck().run()
    assert result.status is Status.WARN
    assert "uv" in result.summary
    assert "scoop" not in result.summary
    assert usage.call_count == 2


def test_missing_caches(tmp_path, usage):
    assert cache_space.CacheSpaceCheck().run().status is Status.INFO
    usage.assert_not_called()


def test_unreadable_cache_does_not_hide_warning(tmp_path, usage):
    (tmp_path / "WinGet").mkdir()
    (tmp_path / "cache").mkdir()
    usage.side_effect = [PermissionError(), SimpleNamespace(free=0)]
    result = cache_space.CacheSpaceCheck().run()
    assert result.status is Status.WARN
    assert len(result.details) == 2


def test_non_windows(usage, monkeypatch):
    monkeypatch.setattr(cache_space.sys, "platform", "linux")
    assert cache_space.CacheSpaceCheck().run().status is Status.INFO
    usage.assert_not_called()
