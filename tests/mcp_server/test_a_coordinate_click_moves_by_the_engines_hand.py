"""browser_click_at leaves the pointer's travel and a click's press to the engine.

It moved with steps=12. A move given a number of steps is the caller's own path
to the engine, which walks it as that many even hops along a straight line, and
the press that followed had no duration. browser_click, for the same page and
the same hand, travels and presses as the engine plans it.
"""
from __future__ import annotations

import asyncio
from types import SimpleNamespace

import pytest

from invisible_playwright_mcp.mcp import actions


class Mouse:
    def __init__(self, calls):
        self.calls = calls

    async def click(self, x, y, **kwargs):
        self.calls.append(("click", x, y, kwargs))

    async def move(self, x, y, **kwargs):
        self.calls.append(("move", x, y, kwargs))

    async def down(self):
        self.calls.append(("down",))

    async def up(self):
        self.calls.append(("up",))


class Page:
    def __init__(self):
        self.calls = []
        self.mouse = Mouse(self.calls)
        self.holding = None  # an Event: set when a wait starts, which then never ends

    async def wait_for_timeout(self, milliseconds):
        self.calls.append(("wait", milliseconds))
        if self.holding is not None:
            self.holding.set()
            await asyncio.Event().wait()

    async def screenshot(self):
        self.calls.append(("screenshot",))
        return b"png"


@pytest.fixture
def page():
    return Page()


@pytest.fixture
def session(page):
    return SimpleNamespace(page=lambda: page)


async def test_a_plain_click_is_the_engines_click(session, page):
    assert await actions.click_at(session, 123.5, 45.25) == b"png"
    assert page.calls == [("click", 123.5, 45.25, {}), ("wait", 400), ("screenshot",)]


async def test_a_hold_travels_as_the_engine_plans_it_and_stays_down(session, page):
    assert await actions.click_at(session, 123.5, 45.25, hold_seconds=1.25) == b"png"
    assert page.calls == [("move", 123.5, 45.25, {}), ("down",), ("wait", 1250), ("up",),
                          ("wait", 400), ("screenshot",)]


async def test_a_cancelled_hold_releases_the_button(session, page):
    page.holding = asyncio.Event()
    task = asyncio.create_task(actions.click_at(session, 1, 2, hold_seconds=1.25))
    await asyncio.wait_for(page.holding.wait(), timeout=5)
    task.cancel()
    with pytest.raises(asyncio.CancelledError):
        await task
    assert page.calls == [("move", 1, 2, {}), ("down",), ("wait", 1250), ("up",)]
