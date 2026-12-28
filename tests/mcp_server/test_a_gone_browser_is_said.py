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

Nothing is retried a number of times. A call made before the death was heard of
may still answer: then the announcement is waited for and the call made once
more, and that one must say it. A deadline only ever says the test is blocked.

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

# A guard against hanging for ever, never a verdict on what the product did.
BLOCKED_AFTER_S = 60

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


async def _in_time(waiting, what: str):
    """The result of `waiting`; the test fails as blocked if none comes."""
    task = asyncio.ensure_future(waiting)
    done, _ = await asyncio.wait({task}, timeout=BLOCKED_AFTER_S)
    if not done:
        task.cancel()
        pytest.fail("blocked: %s (%d s)" % (what, BLOCKED_AFTER_S))
    return task.result()


def _watch() -> asyncio.Event:
    """Set when the wrapper announces the context of this browser closed."""
    closed = asyncio.Event()
    server.work.session("main")._context.on("close", lambda *_: closed.set())
    return closed


async def _heard(closed: asyncio.Event) -> None:
    await _in_time(closed.wait(), "the killed browser was never announced closed")


async def _raised_by(call):
    try:
        await _in_time(call(), "a call on a killed browser never ended")
    except Exception as raised:
        return raised
    return None


async def _what_it_says(call, closed: asyncio.Event):
    """What `call` raises on a killed browser, or None if it still answers once
    the death has been heard of.

    The engine is ended from outside and the wrapper notices when its pipe goes,
    so a call made before that may answer: the announcement is waited for, not
    guessed with a pause, and the call is made a second time.
    """
    raised = await _raised_by(call)
    if raised is None:
        await _heard(closed)
        raised = await _raised_by(call)
    return raised


@pytest.mark.parametrize("when", ("at-once", "noticed"))
@pytest.mark.parametrize("mode", MODES)
@pytest.mark.parametrize("tool", CALLS)
async def test_the_first_tool_to_meet_a_killed_browser_says_it_is_gone(tool, mode, when, tmp_path, engine):
    await _open(4242, mode, tmp_path)
    closed = _watch()
    _kill(engine)
    if when == "noticed":
        await _heard(closed)

    told = await _what_it_says(CALLS[tool], closed)

    assert told is not None, "the browser was killed and %s still answered" % tool
    assert str(told) == GONE % "main", (
        "a killed engine reached the model through %s as %r" % (tool, str(told)))


@pytest.mark.parametrize("mode", MODES)
async def test_the_list_forgets_a_killed_browser(mode, tmp_path, engine):
    await _open(4242, mode, tmp_path)
    closed = _watch()
    _kill(engine)

    listed = json.loads(await _in_time(server.browser_list(), "the list never came"))
    if listed["browsers"]:
        await _heard(closed)
        listed = json.loads(await _in_time(server.browser_list(), "the list never came"))

    assert listed["browsers"] == [], "a killed browser is still listed: %s" % listed
    assert listed["note"] == NOT_OPEN % "main"


@pytest.mark.parametrize("mode", MODES)
async def test_a_killed_browser_comes_back_as_the_same_person(mode, tmp_path, engine):
    await _open(31337, mode, tmp_path)
    closed = _watch()
    _kill(engine)

    told = await _what_it_says(lambda: server.browser_navigate(PAGE), closed)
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
    async def _started() -> None:
        while "waiting" not in await server.browser_read_text("h1"):
            await asyncio.sleep(0.25)

    await _in_time(_started(), "the script never started")

    await server.browser_close()

    with pytest.raises(RuntimeError) as told:
        await _in_time(pending, "the command cut by the close never ended")
    assert str(told.value) == NOT_OPEN % "main", (
        "a browser closed by browser_close was reported as %r" % str(told.value))
