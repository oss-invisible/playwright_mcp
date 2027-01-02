"""A passkey request the page waits on is said by browser_snapshot and
browser_status, and browser_cancel_passkey cancels it as a person's Cancel does.

A page that calls `navigator.credentials.get()` waits on the browser's own
security-key prompt, which no click, key or screenshot reaches (`passkey.py`).
The first tests start no browser: the wrapper's two functions are replaced, and
the SERVER'S TOOLS are what is asked, so what is held is what a caller reads.
The e2e one holds the outcome in a real page: the request waits, the snapshot
says so, and after the cancel the page reads a rejection.
"""
from __future__ import annotations

import asyncio
import http.server
import json
import threading
from types import SimpleNamespace

import pytest

from invisible_playwright_mcp.link import text_of
from invisible_playwright_mcp.mcp import actions, dialogs, passkey, server
from invisible_playwright_mcp.mcp.work import Work

URL = "https://accounts.example/confirm"


class _Page:
    url = URL


class _Site:
    """A session that launches nothing, on one page."""

    def __init__(self, **kwargs):
        self.dialogs = dialogs.Dialogs()
        self.the_page = _Page()

    async def start(self):
        pass

    async def close(self):
        pass

    def is_usable(self):
        return True

    def page(self):
        return self.the_page

    async def describe_pages(self):
        return [{"url": URL, "active": True}]


class _Engine:
    """The wrapper's two functions, on a page that waits or not. `asked` is
    every page a function was called with."""

    def __init__(self, waits=True):
        self.waits = waits
        self.asked = []

    async def webauthn_request_pending(self, page):
        self.asked.append(("pending", page))
        return self.waits

    async def cancel_webauthn_request(self, page):
        self.asked.append(("cancel", page))
        was, self.waits = self.waits, False
        return was


@pytest.fixture
def site(monkeypatch):
    w = Work("default", factory=_Site)
    s = _Site()
    w._open["main"] = s
    w._launched["main"] = {"seed": 1}
    monkeypatch.setattr(server, "work", w)

    async def documents(session):
        return [SimpleNamespace(target=session.page())]

    async def snapshot_document(target):
        return {"title": "Confirm it's you", "interactive_elements": []}

    monkeypatch.setattr(actions, "documents", documents)
    monkeypatch.setattr(actions, "_snapshot_document", snapshot_document)
    return s


def _engine(monkeypatch, engine):
    """The wrapper as `passkey` reaches it: `engine`, or one with neither
    function (an invisible-playwright older than them) when None."""
    wrapper = SimpleNamespace()
    if engine is not None:
        wrapper.webauthn_request_pending = engine.webauthn_request_pending
        wrapper.cancel_webauthn_request = engine.cancel_webauthn_request
    monkeypatch.setattr(passkey, "_wrapper", wrapper)
    return engine


async def test_the_snapshot_says_a_waiting_request_first_and_nothing_otherwise(site, monkeypatch):
    engine = _engine(monkeypatch, _Engine(waits=True))
    shown = json.loads(await server.browser_snapshot())
    assert list(shown)[0] == "passkey" and shown["passkey"] == passkey.WAITING
    assert engine.asked == [("pending", site.the_page)]

    engine.waits = False
    assert "passkey" not in json.loads(await server.browser_snapshot())


async def test_the_status_carries_it_as_data_and_says_it_in_words(site, monkeypatch):
    engine = _engine(monkeypatch, _Engine(waits=True))
    status = await server.browser_status()
    assert not status.isError, text_of(status)
    assert status.structuredContent["passkey_prompt"] is True
    assert passkey.WAITING in text_of(status)

    engine.waits = False
    status = await server.browser_status()
    assert status.structuredContent["passkey_prompt"] is False
    assert "passkey" not in text_of(status)


async def test_the_cancel_reaches_the_page_a_command_drives_and_says_what_it_did(site, monkeypatch):
    engine = _engine(monkeypatch, _Engine(waits=True))
    assert await server.browser_cancel_passkey() == passkey.CANCELLED
    assert engine.asked == [("cancel", site.the_page)]
    # Nothing waits any more: it is said, and nothing is claimed.
    assert await server.browser_cancel_passkey() == passkey.NOTHING
    assert json.loads(await server.browser_snapshot()).get("passkey") is None


async def test_an_engine_that_cannot_tell_is_null_and_its_cancel_says_why(site, monkeypatch):
    """Known-bad: an engine without the command answered as "nothing waits".
    The wrapper raises NotImplementedError there."""
    class _Old(_Engine):
        async def webauthn_request_pending(self, page):
            raise NotImplementedError("Page.webAuthnRequestPending is not in this engine")

        async def cancel_webauthn_request(self, page):
            raise NotImplementedError("Page.cancelWebAuthnRequest is not in this engine")

    _engine(monkeypatch, _Old())
    assert "passkey" not in json.loads(await server.browser_snapshot())
    assert (await server.browser_status()).structuredContent["passkey_prompt"] is None
    with pytest.raises(RuntimeError, match="cannot cancel a passkey request"):
        await server.browser_cancel_passkey()


async def test_a_wrapper_without_the_functions_is_the_same_as_an_engine_without_them(site, monkeypatch):
    _engine(monkeypatch, None)
    assert "passkey" not in json.loads(await server.browser_snapshot())
    assert (await server.browser_status()).structuredContent["passkey_prompt"] is None
    with pytest.raises(RuntimeError, match="cannot cancel a passkey request"):
        await server.browser_cancel_passkey()


async def test_a_browser_gone_under_the_question_is_gone_not_unknown(site, monkeypatch):
    from invisible_playwright.async_api import TargetClosedError

    class _Gone(_Engine):
        async def webauthn_request_pending(self, page):
            raise TargetClosedError()

    _engine(monkeypatch, _Gone())
    with pytest.raises(RuntimeError, match="browser is gone"):
        await server.browser_status()


#: A page that starts a request from a real click and keeps its outcome.
PAGE = b"""<!doctype html><meta charset=utf-8><title>Confirm it's you</title>
<button id=key>Use a security key</button>
<script>
window.__outcome = null;
document.getElementById('key').addEventListener('click', () => {
  window.__outcome = 'waiting';
  navigator.credentials.get({publicKey: {challenge: crypto.getRandomValues(new Uint8Array(32)),
    allowCredentials: [{type: 'public-key', id: crypto.getRandomValues(new Uint8Array(32))}]}})
    .then(() => { window.__outcome = 'resolved'; }, e => { window.__outcome = e.name; });
});
</script>"""


@pytest.fixture
def local():
    class Handler(http.server.BaseHTTPRequestHandler):
        def do_GET(self):
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(PAGE)))
            self.end_headers()
            self.wfile.write(PAGE)

        def log_message(self, *args):
            pass

    httpd = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    thread = threading.Thread(target=httpd.serve_forever, daemon=True)
    thread.start()
    try:
        # localhost and not 127.0.0.1: an address is not a valid relying party.
        yield "http://localhost:%d/" % httpd.server_port
    finally:
        httpd.shutdown()
        httpd.server_close()
        thread.join()


@pytest.fixture
async def browser(monkeypatch, tmp_path):
    for name in ("STEALTHFOX_PROFILE_DIR", "STEALTHFOX_PROXY", "STEALTHFOX_SEED"):
        monkeypatch.delenv(name, raising=False)
    monkeypatch.setenv("STEALTHFOX_HEADLESS", "1")
    monkeypatch.setattr("tempfile.tempdir", str(tmp_path))
    work = Work("passkey-e2e")
    monkeypatch.setattr(server, "work", work)
    opened = await server.browser_open()
    assert not opened.isError, text_of(opened)
    try:
        yield work
    finally:
        await work.close_all()


async def _outcome(work):
    page = work._open["main"].page()
    return await page.evaluate("window.__outcome")


@pytest.mark.e2e
async def test_a_waiting_request_is_said_and_the_cancel_rejects_it_in_the_page(browser, local):
    await server.browser_navigate(local)
    if (await server.browser_status()).structuredContent["passkey_prompt"] is None:
        pytest.skip("this engine cannot tell a passkey request: it has no Page.webAuthnRequestPending yet")
    assert await server.browser_cancel_passkey() == passkey.NOTHING

    await server.browser_click("#key")
    for _ in range(300):
        if (await server.browser_status()).structuredContent["passkey_prompt"]:
            break
        await asyncio.sleep(0.1)
    else:
        pytest.fail("the request never waited (page: %r)" % await _outcome(browser))
    assert json.loads(await server.browser_snapshot())["passkey"] == passkey.WAITING
    assert await _outcome(browser) == "waiting"

    assert await server.browser_cancel_passkey() == passkey.CANCELLED
    for _ in range(300):
        if await _outcome(browser) != "waiting":
            break
        await asyncio.sleep(0.1)
    # The rejection a person's Cancel gives; the wrapper's e2e test compares
    # the two exactly, here it is enough that the page was told no.
    assert await _outcome(browser) == "NotAllowedError"
    assert (await server.browser_status()).structuredContent["passkey_prompt"] is False
    assert "passkey" not in json.loads(await server.browser_snapshot())
