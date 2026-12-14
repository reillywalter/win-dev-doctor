"""Tests for listening TCP port detection."""

from __future__ import annotations

import json
import os
import socket
from types import SimpleNamespace

import psutil
from typer.testing import CliRunner

from win_dev_doctor import cli
from win_dev_doctor.checks import ports
from win_dev_doctor.checks.ports import PortEntry, list_listening_ports


def test_list_listening_ports_detects_local_socket() -> None:
    srv = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    srv.bind(("127.0.0.1", 0))
    srv.listen(1)
    port = srv.getsockname()[1]
    try:
        matches = list_listening_ports(port_filter=port)
        assert len(matches) >= 1
        assert any(m.port == port for m in matches)
    finally:
        srv.close()


def test_global_access_denied_falls_back_to_current_process(monkeypatch) -> None:
    def denied(*, kind):
        raise psutil.AccessDenied()

    conn = SimpleNamespace(
        status=psutil.CONN_LISTEN,
        laddr=SimpleNamespace(ip="127.0.0.1", port=45678),
        pid=os.getpid(),
    )
    monkeypatch.setattr(psutil, "net_connections", denied)
    monkeypatch.setattr(ports, "_own_process_connections", lambda: [conn])
    monkeypatch.setattr(ports, "_describe_pid", lambda pid: ("test", "", "", ""))

    entries = ports.list_listening_ports(port_filter=45678)

    assert len(entries) == 1
    assert entries[0].pid == os.getpid()
    assert entries[0].port == 45678


def test_list_listening_ports_filters_by_process_name(monkeypatch) -> None:
    conns = [
        SimpleNamespace(status=psutil.CONN_LISTEN, laddr=SimpleNamespace(ip="127.0.0.1", port=3000), pid=101),
        SimpleNamespace(status=psutil.CONN_LISTEN, laddr=SimpleNamespace(ip="127.0.0.1", port=8000), pid=202),
        SimpleNamespace(status=psutil.CONN_LISTEN, laddr=SimpleNamespace(ip="0.0.0.0", port=2375), pid=303),
    ]
    names = {
        101: ("node.exe", "C:/node/node.exe", "node server.js", "node server.js"),
        202: ("python.exe", "C:/py/python.exe", "python -m uvicorn", "python -m uvicorn"),
        303: ("com.docker.backend.exe", "C:/docker/backend.exe", "", ""),
    }
    monkeypatch.setattr(psutil, "net_connections", lambda *, kind: conns)
    monkeypatch.setattr(ports, "_describe_pid", lambda pid: names[pid])

    node_entries = ports.list_listening_ports(process_filter="NODE")
    assert [e.port for e in node_entries] == [3000]

    docker_entries = ports.list_listening_ports(process_filter="docker")
    assert [e.port for e in docker_entries] == [2375]

    combined = ports.list_listening_ports(port_filter=8000, process_filter="python")
    assert [e.port for e in combined] == [8000]

    assert ports.list_listening_ports(port_filter=3000, process_filter="python") == []


def test_cli_ports_process_filter_json_count_and_validation(monkeypatch) -> None:
    captured: list[dict] = []

    def fake_list(*, dev_only=False, port_filter=None, process_filter=None, **kwargs):
        captured.append({"dev_only": dev_only, "port_filter": port_filter, "process_filter": process_filter})
        all_entries = [
            PortEntry(
                port=3000,
                address="127.0.0.1",
                pid=101,
                process_name="node.exe",
                exe="node.exe",
                cmdline="node server.js",
            ),
            PortEntry(
                port=8000,
                address="127.0.0.1",
                pid=202,
                process_name="python.exe",
                exe="python.exe",
                cmdline="python -m uvicorn",
            ),
        ]
        if process_filter:
            needle = process_filter.lower()
            all_entries = [e for e in all_entries if needle in e.process_name.lower()]
        if port_filter is not None:
            all_entries = [e for e in all_entries if e.port == port_filter]
        return all_entries

    monkeypatch.setattr(cli, "list_listening_ports", fake_list)
    runner = CliRunner()

    res_json = runner.invoke(cli.app, ["ports", "--process", "node", "--json"])
    assert res_json.exit_code == 0, res_json.output
    data = json.loads(res_json.output)
    assert len(data) == 1
    assert data[0]["process"] == "node.exe"
    assert captured[-1] == {"dev_only": False, "port_filter": None, "process_filter": "node"}

    res_count = runner.invoke(cli.app, ["ports", "--process", "python", "--count"])
    assert res_count.exit_code == 0
    assert res_count.output.strip() == "1"

    res_empty = runner.invoke(cli.app, ["ports", "--process", "postgres"])
    assert res_empty.exit_code == 0
    assert "postgres" in res_empty.output

    res_blank = runner.invoke(cli.app, ["ports", "--process", "   "])
    assert res_blank.exit_code == 2
