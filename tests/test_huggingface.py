"""Hugging Face CLI discovery and default cache size."""

from unittest.mock import Mock, call

import pytest

from win_dev_doctor.checks import huggingface
from win_dev_doctor.models import Status


@pytest.fixture
def lookup(monkeypatch, tmp_path):
    monkeypatch.setattr(huggingface.Path, "home", lambda: tmp_path)
    lookup = Mock(return_value=None)
    monkeypatch.setattr(huggingface, "which_tool", lookup)
    return lookup


def test_prefers_hf_without_requiring_a_cache(lookup):
    lookup.return_value = "hf.exe"
    result = huggingface.HuggingFaceCheck().run()
    assert result.status is Status.OK
    assert "hf" in result.summary
    assert not result.details
    lookup.assert_called_once_with("hf")


def test_detects_legacy_cli(lookup):
    lookup.side_effect = [None, "huggingface-cli.exe"]
    result = huggingface.HuggingFaceCheck().run()
    assert result.status is Status.OK
    assert "huggingface-cli" in result.summary
    assert lookup.call_args_list == [call("hf"), call("huggingface-cli")]


def test_reports_cache_even_without_cli(lookup, tmp_path):
    cache = tmp_path / ".cache" / "huggingface"
    (cache / "hub").mkdir(parents=True)
    (cache / "hub" / "model.bin").write_bytes(b"x" * 1024)
    (cache / "other.bin").write_bytes(b"y" * 512)
    result = huggingface.HuggingFaceCheck().run()
    assert result.status is Status.INFO
    assert "1.5 KB" in result.details[0]
    assert "model.bin" not in result.details[0]


def test_missing_cli_does_not_create_cache(lookup, tmp_path):
    result = huggingface.HuggingFaceCheck().run()
    assert result.status is Status.INFO
    assert not result.details
    assert not (tmp_path / ".cache").exists()


def test_does_not_scan_linked_cache_root(lookup, tmp_path, monkeypatch):
    (tmp_path / ".cache" / "huggingface").mkdir(parents=True)
    monkeypatch.setattr(huggingface, "_is_link_like", lambda st: True)
    measure = Mock()
    monkeypatch.setattr(huggingface, "directory_size", measure)
    huggingface.HuggingFaceCheck().run()
    measure.assert_not_called()
