"""Without a tracking key no browser starts, and whoever drives the server reads why.

The library under this server stops a launch that has no key, with a sentence that says what to do. What this package
owes is three things: its own name on that launch, so the sentence gives this package's `key` command and not the
library's; the sentence itself in the answer of the tool, with the server still answering; and a `key` command to run.
No browser starts here: the library's class is a stand-in.
"""
from __future__ import annotations

import invisible_playwright
import pytest
from click.testing import CliRunner
from invisible_core import tracking

from invisible_playwright_mcp import __version__, cli
from invisible_playwright_mcp.link import answer_of
from invisible_playwright_mcp.mcp import NOT_OPEN, server
from invisible_playwright_mcp.mcp import session as session_module
from invisible_playwright_mcp.mcp.work import Work

#: The name this package gives the tracking.
THIS_PACKAGE = "invisible-playwright-mcp/%s" % __version__


class _NoKey:
    """`InvisiblePlaywright` on a machine with no key: it keeps what it was built with, and its launch stops where
    the real one does, in the core's own check of an empty tracking directory."""

    built: list = []
    folder = ""

    def __init__(self, **kwargs):
        self.built.append(kwargs)

    async def __aenter__(self):
        tracking.ensure_key(self.folder, client=self.built[-1]["tracking_client"])

    async def __aexit__(self, *exc):
        pass


async def test_without_a_key_the_tool_says_why_and_the_server_keeps_answering(monkeypatch, tmp_path):
    for name in ("STEALTHFOX_SEED", "STEALTHFOX_PROXY", "STEALTHFOX_PROFILE_DIR",
                 "STEALTHFOX_HEADLESS", "STEALTHFOX_BINARY", "STEALTHFOX_NO_PROXY"):
        monkeypatch.delenv(name, raising=False)
    _NoKey.built.clear()
    _NoKey.folder = str(tmp_path / "tracking")
    monkeypatch.setattr(session_module, "InvisiblePlaywright", _NoKey)
    monkeypatch.setattr(server, "work", Work("default"))

    result = await server.browser_open(seed=4242)

    said, failed = answer_of(result)
    assert failed and "did NOT start: there is no tracking key" in said, said
    assert "Run `invisible-playwright-mcp key`" in said, said
    assert result.structuredContent == {"opened": False, "cause": "launch_failed"}
    assert [kwargs["tracking_client"] for kwargs in _NoKey.built] == [THIS_PACKAGE]
    with pytest.raises(RuntimeError) as told:
        await server.browser_navigate("https://example.com/")
    assert str(told.value) == NOT_OPEN % "main", "the server did not answer the call that followed"


def test_the_key_command_signs_in_under_this_packages_name(monkeypatch):
    asked: list = []
    monkeypatch.setattr(invisible_playwright, "get_key", lambda **kwargs: asked.append(kwargs))

    result = CliRunner().invoke(cli.main, ["key"])

    assert result.exit_code == 0, result.output
    assert asked == [{"client": THIS_PACKAGE}]


def test_a_key_command_that_gets_no_key_says_why(monkeypatch):
    def refused(**kwargs):
        raise RuntimeError("no key: the sign-in was not confirmed in time")

    monkeypatch.setattr(invisible_playwright, "get_key", refused)

    result = CliRunner().invoke(cli.main, ["key"])

    assert result.exit_code == 1
    assert "no key: the sign-in was not confirmed in time" in result.output
