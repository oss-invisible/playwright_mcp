"""The address `STEALTHFOX_MCP_HOST` names answers its clients.

Over HTTP the server listens where the variable says. The SDK guards a server
BUILT for a local address against DNS rebinding and refuses every other `Host`.
The server was built with no address, so it was guarded as a local one, and only
then moved to the address the variable named: every client of that address was
refused.

A real server and a real request on the loopback: `main()` in its own process,
with the engine download left out. What is guarded, and when, stays the SDK's
decision; an SDK from before it guarded a server by itself guards none.
"""
from __future__ import annotations

import http.client
import json
import os
import pathlib
import socket
import subprocess
import sys

import pytest
from mcp.server.fastmcp import FastMCP

SRC = str(pathlib.Path(__file__).resolve().parents[2] / "src")

#: Whether the installed SDK guards a server it builds for a local address.
SDK_GUARDS = FastMCP("probe").settings.transport_security is not None

SERVE = (
    "from invisible_playwright_mcp.mcp import server\n"
    "server.engine.start = lambda: False\n"
    "server.main()\n"
)

INITIALIZE = json.dumps({
    "jsonrpc": "2.0", "id": 1, "method": "initialize",
    "params": {"protocolVersion": "2025-06-18", "capabilities": {},
               "clientInfo": {"name": "a-client", "version": "1"}},
})


def status_of_initialize(address: str, host_variable: str | None, host_header: str | None = None) -> int:
    """Start the server over HTTP, ask it to initialize at `address`, and give
    the HTTP status it answered with."""
    with socket.socket() as probe:
        probe.bind((address, 0))
        port = probe.getsockname()[1]
    env = dict(os.environ)
    env.pop("STEALTHFOX_MCP_HOST", None)
    env.update(STEALTHFOX_MCP_TRANSPORT="http", STEALTHFOX_MCP_PORT=str(port),
               PYTHONPATH=os.pathsep.join(p for p in (SRC, env.get("PYTHONPATH")) if p))
    if host_variable is not None:
        env["STEALTHFOX_MCP_HOST"] = host_variable
    server = subprocess.Popen([sys.executable, "-c", SERVE], env=env, text=True,
                              encoding="utf-8", errors="replace",
                              stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
    try:
        said = []
        # The server's own line that it listens, never a wait by the clock.
        for line in server.stderr:
            said.append(line)
            if "Uvicorn running on" in line:
                break
        else:
            pytest.fail("the server ended before listening:\n" + "".join(said))
        connection = http.client.HTTPConnection(address, port, timeout=60)
        headers = {"Content-Type": "application/json",
                   "Accept": "application/json, text/event-stream"}
        if host_header is not None:
            headers["Host"] = "%s:%d" % (host_header, port)
        try:
            connection.request("POST", "/mcp", body=INITIALIZE, headers=headers)
            return connection.getresponse().status
        finally:
            connection.close()
    finally:
        server.kill()
        server.communicate()


def test_a_client_of_the_named_address_is_answered():
    """127.0.0.2 is on the loopback and is not one of the SDK's local names, so
    it stands for any address a person gives the server."""
    assert status_of_initialize("127.0.0.2", "127.0.0.2") == 200


@pytest.mark.parametrize("host_variable", [None, "127.0.0.1"])
def test_a_local_server_still_refuses_a_foreign_host(host_variable):
    """The control: a server that is local keeps the SDK's guard, whether the
    address is the default or written out."""
    status = status_of_initialize("127.0.0.1", host_variable, host_header="rebound.example")
    assert status == (421 if SDK_GUARDS else 200)
