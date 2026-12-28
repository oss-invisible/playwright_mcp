"""A browser that REALLY dies says so, against a real engine, on both systems.

`Work` turns a dead browser into `GONE`, and `test_open_first.py` proves that
against a stand-in whose death the test scripts. What happens in the world is
that Firefox goes away - crashed, or a window closed by hand - and what the
wrapper does then is a fact about the wrapper, not about this package: its
context and its pages close, and a command may find no page rather than raise
a closed target. So these kill the engine for real, in both shapes a browser
is opened in (with a profile, where the session holds only a context, and
without one), and ask each kind of tool.

Twice each: at once, when the call meets the engine as it goes, and after the
wrapper has announced the context closed - a browser that crashed a while ago,
when nothing is in flight and a command finds no page rather than a closed
target.

A browser WE close is not a death: the last test closes under a running call.

⛔ AND THEY KILL ONLY WHAT THEY STARTED: a process is ended only when it runs
from the folder of the engine under test and was born after the launch.
"""
from __future__ import annotations

import asyncio
import json
import os
import signal
import subprocess
import sys

import pytest

from invisible_playwright_mcp.link import text_of
from invisible_playwright_mcp.mcp import GONE, NOT_OPEN, server

BINARY = os.environ.get("STEALTHFOX_BINARY")

pytestmark = [
    pytest.mark.e2e,
    pytest.mark.skipif(not BINARY or sys.platform not in ("win32", "linux"),
                       reason="a real engine, on a system whose processes this test can list"),
]

PAGE = "data:text/html,<h1>alive</h1><input id=q>"
MODES = ("profile", "no-profile")

# One call of each kind of tool: what acts, what reads, what runs a script,
# what types, and the two that only ask the server.
CALLS = {
    "navigate": lambda: server.browser_navigate(PAGE),
    "click": lambda: server.browser_click("#q"),
    "type": lambda: server.browser_type("#q", "x"),
    "evaluate": lambda: server.browser_evaluate("1"),
    "read_text": lambda: server.browser_read_text(),
    "snapshot": lambda: server.browser_snapshot(),
    "screenshot": lambda: server.browser_take_screenshot(),
    "status": lambda: server.browser_status(),
    "network": lambda: server.browser_network(),
}


def _same(path: str) -> str:
    return os.path.normcase(os.path.realpath(path))


def _engine_pids() -> set:
    """Every process of this machine that runs from the folder of the engine."""
    folder = os.path.join(_same(os.path.dirname(BINARY)), "")
    images = []
    if sys.platform == "win32":
        out = subprocess.run(
            ["powershell", "-NoProfile", "-Command",
             "Get-CimInstance Win32_Process | Where-Object ExecutablePath "
             "| ForEach-Object { '{0}|{1}' -f $_.ProcessId, $_.ExecutablePath }"],
            capture_output=True, text=True, check=True)
        for line in out.stdout.splitlines():
            pid, bar, path = line.partition("|")
            if bar:
                images.append((int(pid), path.strip()))
    else:
        for entry in os.listdir("/proc"):
            if entry.isdigit():
                try:
                    images.append((int(entry), os.readlink("/proc/%s/exe" % entry)))
                except OSError:
                    continue  # ended, a kernel thread, or somebody else's
    return {pid for pid, path in images if _same(path).startswith(folder)}


def _end(pids) -> None:
    for pid in pids:
        try:
            os.kill(pid, signal.SIGKILL if sys.platform == "linux" else signal.SIGTERM)
        except OSError:
            continue  # gone by itself, after its parent


@pytest.fixture
async def engine():
    """The engine processes born during one test, ended whatever the test did."""
    before = _engine_pids()
    yield lambda: _engine_pids() - before
    await server.work.close_all()
    _end(_engine_pids() - before)


async def _open(seed: int, mode: str, tmp_path) -> None:
    profile = str(tmp_path / "person") if mode == "profile" else ""
    said = text_of(await server.browser_open(seed=seed, profile=profile))
    assert "seed %d" % seed in said, said
    assert ("profile: none" in said) == (mode == "no-profile"), said
    await server.browser_navigate(PAGE)


def _kill(engine) -> None:
    mine = engine()
    assert mine, "no engine process appeared, so nothing was really opened"
    _end(mine)


async def _until_it_refuses(call):
    """What `call` finally raised, or None.

    The engine is ended from outside and the wrapper notices when its pipe
    goes, which is not instant, so this is a bounded loop rather than a sleep.
    """
    for _ in range(40):
        try:
            await call()
        except Exception as raised:
            return raised
        await asyncio.sleep(0.25)
    return None


@pytest.mark.parametrize("when", ("at-once", "noticed"))
@pytest.mark.parametrize("mode", MODES)
@pytest.mark.parametrize("tool", CALLS)
async def test_the_first_tool_to_meet_a_killed_browser_says_it_is_gone(tool, mode, when, tmp_path, engine):
    await _open(4242, mode, tmp_path)
    noticed = asyncio.Event()
    server.work.session("main")._context.on("close", lambda *_: noticed.set())
    _kill(engine)
    if when == "noticed":
        await asyncio.wait_for(noticed.wait(), 60)

    told = await _until_it_refuses(CALLS[tool])

    assert told is not None, "the browser was killed and %s still answered" % tool
    assert str(told) == GONE % "main", (
        "a killed engine reached the model through %s as %r" % (tool, str(told)))


@pytest.mark.parametrize("mode", MODES)
async def test_the_list_forgets_a_killed_browser(mode, tmp_path, engine):
    await _open(4242, mode, tmp_path)
    _kill(engine)

    for _ in range(40):
        listed = json.loads(await server.browser_list())
        if not listed["browsers"]:
            break
        await asyncio.sleep(0.25)

    assert listed["browsers"] == [], "a killed browser is still listed: %s" % listed
    assert listed["note"] == NOT_OPEN % "main"


@pytest.mark.parametrize("mode", MODES)
async def test_a_killed_browser_comes_back_as_the_same_person(mode, tmp_path, engine):
    await _open(31337, mode, tmp_path)
    _kill(engine)

    told = await _until_it_refuses(lambda: server.browser_navigate(PAGE))
    assert str(told) == GONE % "main"
    # It is forgotten, so the next open starts clean.
    with pytest.raises(RuntimeError) as again:
        await server.browser_status()
    assert str(again.value) == NOT_OPEN % "main"

    await server.browser_open()
    assert "seed 31337" in text_of(await server.browser_status()), (
        "the browser that came back is not the person the session was")
    await server.browser_navigate(PAGE)


@pytest.mark.parametrize("mode", MODES)
async def test_a_browser_we_close_under_a_call_is_not_reported_as_dead(mode, tmp_path, engine):
    await _open(4242, mode, tmp_path)
    pending = asyncio.create_task(server.browser_evaluate(
        "(document.querySelector('h1').textContent = 'waiting',"
        " new Promise(done => setTimeout(done, 120000)))"))
    for _ in range(40):
        if "waiting" in await server.browser_read_text("h1"):
            break
        await asyncio.sleep(0.25)
    else:
        pytest.fail("the script never started")

    await server.browser_close()

    with pytest.raises(RuntimeError) as told:
        await asyncio.wait_for(pending, 60)
    assert str(told.value) == NOT_OPEN % "main", (
        "a browser closed by browser_close was reported as %r" % str(told.value))
