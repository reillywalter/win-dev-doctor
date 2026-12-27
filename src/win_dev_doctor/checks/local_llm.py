"""Check local LLM servers (llama-server, vLLM, Jan) and whether another program holds their default ports."""

from __future__ import annotations

import http.client
import json
from concurrent.futures import ThreadPoolExecutor
from typing import NamedTuple

from win_dev_doctor.models import BaseCheck, CheckResult, Status
from win_dev_doctor.tool_lookup import which_tool


class _Runtime(NamedTuple):
    name: str
    command: str
    ports: tuple[int, ...]
    # Ports that only older versions use: worth a look, but never a conflict.
    old_ports: tuple[int, ...] = ()


_RUNTIMES = (
    # llama.cpp moved its default port from 8080 to 9931 in October 2026.
    _Runtime("llama-server", "llama-server", (9931,), (8080,)),
    _Runtime("vLLM", "vllm", (8000,)),
    # The Jan desktop app serves on 1337, its `jan serve` command on 6767.
    _Runtime("Jan", "jan", (1337, 6767)),
)

_CLOSED = "closed"
_LLM = "LLM API answers"
_LOCKED = "in use, asks for an API key"
_OTHER = "in use by another program"


def _probe(port: int) -> str:
    """Say what is on a local port, by asking for the model list that all three servers offer."""
    conn = http.client.HTTPConnection("127.0.0.1", port, timeout=0.4)
    try:
        try:
            conn.connect()
        except OSError:
            return _CLOSED
        assert conn.sock is not None
        conn.sock.settimeout(2)
        conn.request("GET", "/v1/models", headers={"Accept": "application/json"})
        response = conn.getresponse()
        if response.status in (401, 403):
            return _LOCKED
        body = json.loads(response.read(1_000_000))
    except (OSError, http.client.HTTPException, ValueError):
        return _OTHER
    finally:
        conn.close()
    is_model_list = isinstance(body, dict) and isinstance(body.get("data"), list)
    return _LLM if response.status == 200 and is_model_list else _OTHER


class LocalLlmCheck(BaseCheck):
    id = "local_llm"
    name = "Local LLM servers"
    category = "ai"
    description = (
        "Check whether llama-server, vLLM or Jan is on PATH or answering on its default port, "
        "and warn when another program holds the port of an installed one."
    )

    def run(self) -> CheckResult:
        ports = [port for runtime in _RUNTIMES for port in runtime.ports + runtime.old_ports]
        with ThreadPoolExecutor(max_workers=len(ports)) as pool:
            state = dict(zip(ports, pool.map(_probe, ports), strict=True))

        found: list[str] = []
        conflicts: list[str] = []
        details: list[str] = []
        for runtime in _RUNTIMES:
            exe = which_tool(runtime.command)
            if exe:
                found.append(f"{runtime.name} installed")
            details.append(f"{runtime.name}: {exe or 'not on PATH'}")
            for port in runtime.ports + runtime.old_ports:
                details.append(f"Port {port} ({runtime.name} default): {state[port]}")
                if state[port] == _LLM:
                    found.append(f"LLM API on :{port}")
                elif exe and state[port] == _OTHER and port in runtime.ports:
                    conflicts.append(f":{port} ({runtime.name})")

        if conflicts:
            return CheckResult(
                check_id=self.id,
                name=self.name,
                category=self.category,
                status=Status.WARN,
                summary=f"Another program uses the default port {', '.join(conflicts)}",
                details=details,
                fix_hint="Stop that program (`wdd ports` can show it), or give the LLM server another port.",
            )
        if found:
            return CheckResult(
                check_id=self.id,
                name=self.name,
                category=self.category,
                status=Status.OK,
                summary=", ".join(found),
                details=details,
            )
        return CheckResult(
            check_id=self.id,
            name=self.name,
            category=self.category,
            status=Status.INFO,
            summary="llama-server, vLLM and Jan are not installed and not running",
            details=details,
        )
