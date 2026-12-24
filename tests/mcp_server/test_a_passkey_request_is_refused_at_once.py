"""A passkey request is refused at once; it never waits for a security key.

Measured 2026-11-25: a site's "confirm it's you" step called
`navigator.credentials.get()`. Firefox answered with its own security-key
prompt, which no tool can see or dismiss, so the promise never settled, the
page's button spun forever and its other sign-in methods were never offered.
The unit test holds what the launch is handed; the e2e one holds the outcome in
a page, where both requests stay pending without `NO_AUTHENTICATOR`.
"""
from __future__ import annotations

import http.server
import threading

import pytest

from invisible_playwright_mcp.mcp import session as session_module
from invisible_playwright_mcp.mcp.session import NO_AUTHENTICATOR, StealthSession


async def test_every_launch_has_no_authenticator_and_keeps_its_own_prefs(monkeypatch):
    handed = {}

    class Launched(Exception):
        pass

    def launch(**kwargs):
        handed.update(kwargs)
        raise Launched

    monkeypatch.setattr(session_module, "InvisiblePlaywright", launch)
    with pytest.raises(Launched):
        await StealthSession(seed=7, extra_prefs={"a.pref": 1}).start()
    assert handed["seed"] == 7
    assert handed["extra_prefs"] == {"a.pref": 1, **NO_AUTHENTICATOR}
    assert not any(NO_AUTHENTICATOR.values())


#: Each request settles within five seconds or says that it is still pending.
REQUESTS = """async () => {
  const race = p => Promise.race([
    p.then(() => 'resolved', e => e.name),
    new Promise(r => setTimeout(() => r('pending'), 5000))]);
  const challenge = new Uint8Array(32);
  return {
    api: typeof PublicKeyCredential,
    get: await race(navigator.credentials.get({publicKey: {
      challenge, rpId: 'localhost', userVerification: 'preferred'}})),
    create: await race(navigator.credentials.create({publicKey: {
      challenge, rp: {id: 'localhost', name: 'test'},
      user: {id: new Uint8Array(16), name: 'u', displayName: 'u'},
      pubKeyCredParams: [{type: 'public-key', alg: -7}]}})),
  };
}"""


@pytest.fixture
def site():
    class Handler(http.server.BaseHTTPRequestHandler):
        def do_GET(self):
            self.send_response(200)
            self.send_header("Content-Type", "text/html")
            self.end_headers()
            self.wfile.write(b"<!doctype html><title>Passkey</title><h1>Confirm it's you</h1>")

        def log_message(self, *_args):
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


@pytest.mark.e2e
async def test_the_page_is_refused_and_can_fall_back(site):
    session = StealthSession(headless=True)
    await session.start()
    try:
        page = await session.new_page()
        await page.goto(site)
        assert await page.evaluate(REQUESTS) == {
            "api": "function", "get": "NotAllowedError", "create": "NotAllowedError"}
    finally:
        await session.close()
