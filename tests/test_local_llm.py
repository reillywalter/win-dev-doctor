from __future__ import annotations

import socket
import threading
from collections.abc import Iterator
from contextlib import contextmanager
from http.server import BaseHTTPRequestHandler, HTTPServer
from unittest.mock import patch

import pytest

from win_dev_doctor.checks import local_llm
from win_dev_doctor.checks.local_llm import LocalLlmCheck
from win_dev_doctor.models import CheckResult, Status


def _run(installed: set[str], ports: dict[int, str]) -> CheckResult:
    with (
        patch.object(local_llm, "which_tool", side_effect=lambda name: name if name in installed else None),
        patch.object(local_llm, "_probe", side_effect=lambda port: ports.get(port, local_llm._CLOSED)),
    ):
        return LocalLlmCheck().run()


def test_nothing_installed_or_running() -> None:
    result = _run(set(), {})
    assert result.status == Status.INFO
    assert result.fix_hint is None


@pytest.mark.parametrize(
    ("command", "name"), [("llama-server", "llama-server"), ("vllm", "vLLM"), ("jan", "Jan")]
)
def test_installed_but_not_running(command: str, name: str) -> None:
    result = _run({command}, {})
    assert result.status == Status.OK
    assert result.summary == f"{name} installed"


@pytest.mark.parametrize("port", [9931, 8080, 8000, 1337, 6767])
def test_running_server_is_found_without_a_command_on_path(port: int) -> None:
    result = _run(set(), {port: local_llm._LLM})
    assert result.status == Status.OK
    assert result.summary == f"LLM API on :{port}"


@pytest.mark.parametrize(
    ("command", "port"), [("llama-server", 9931), ("vllm", 8000), ("jan", 1337), ("jan", 6767)]
)
def test_other_program_on_the_port_of_an_installed_server_warns(command: str, port: int) -> None:
    result = _run({command}, {port: local_llm._OTHER})
    assert result.status == Status.WARN
    assert f":{port}" in result.summary
    assert result.fix_hint


def test_busy_port_is_no_conflict_when_its_server_is_not_installed() -> None:
    # 8000 and 8080 are popular with ordinary web servers.
    assert _run(set(), {8000: local_llm._OTHER, 8080: local_llm._OTHER}).status == Status.INFO


def test_old_llama_server_port_is_never_a_conflict() -> None:
    assert _run({"llama-server"}, {8080: local_llm._OTHER}).status == Status.OK


def test_server_that_asks_for_a_key_is_not_called_a_conflict() -> None:
    result = _run({"vllm"}, {8000: local_llm._LOCKED})
    assert result.status == Status.OK
    assert any("asks for an API key" in line for line in result.details)


@contextmanager
def _serve(status: int, body: bytes) -> Iterator[int]:
    class Handler(BaseHTTPRequestHandler):
        def do_GET(self) -> None:
            self.send_response(status if self.path == "/v1/models" else 500)
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, format: str, *args: object) -> None:
            pass

    server = HTTPServer(("127.0.0.1", 0), Handler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        yield server.server_port
    finally:
        server.shutdown()
        server.server_close()
        thread.join()


@pytest.mark.parametrize(
    ("status", "body", "expected"),
    [
        (200, b'{"object": "list", "data": [{"id": "demo"}]}', local_llm._LLM),
        (401, b'{"error": "Unauthorized"}', local_llm._LOCKED),
        (200, b"<html>dev server</html>", local_llm._OTHER),
        (200, b"\xff\xfe\xff", local_llm._OTHER),
        (200, b"[]", local_llm._OTHER),
        (404, b'{"data": []}', local_llm._OTHER),
    ],
)
def test_probe_reads_the_answer(status: int, body: bytes, expected: str) -> None:
    with _serve(status, body) as port:
        assert local_llm._probe(port) == expected


def test_probe_closed_port() -> None:
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))  # bound but not listening
        assert local_llm._probe(sock.getsockname()[1]) == local_llm._CLOSED
