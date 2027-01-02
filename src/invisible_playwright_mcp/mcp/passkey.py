"""A passkey or security-key request the page waits on, and the person's Cancel
for it.

⛔ NO TOOL COULD REACH IT. A page that calls `navigator.credentials.get()` or
`create()` hands the request to the browser, which shows its own prompt ("use
your security key") on Linux, or the system's dialog on Windows. Neither is in
the page: no snapshot, screenshot, click or key sees it or dismisses it, and no
key will ever be plugged in. The page waits for minutes, its button spins, and
the password or code it would fall back to is never offered. Measured
2026-11-25 on a site's "confirm it's you" step.

The page must see what a person's browser does, so the request is not refused
by turning the authenticators off (a refusal in milliseconds is something no
person's browser gives). It is cancelled when the caller asks, with the call the
prompt's Cancel button makes (`nsIWebAuthnService.cancel`), through the engine's
`Page.cancelWebAuthnRequest` (`automation/webauthn-cancel`) and the wrapper's
`cancel_webauthn_request`. The page gets the rejection a person's Cancel gives.

  browser_snapshot   says `passkey` in front of the elements while a request
                     waits, so the caller learns why the page does not move.
  browser_status     `passkey_prompt` as data: true, false, or null when this
                     engine cannot tell.
  browser_cancel_passkey   cancels it; says so when nothing waits.

⛔ AN ENGINE OR A WRAPPER WITHOUT THE COMMAND IS SAID, NEVER GUESSED. The
snapshot then says nothing about it (it cannot know), the status says null, and
the cancel answers the sentence that names what is missing.
"""
from __future__ import annotations

from typing import Any, Optional

from invisible_playwright import async_api as _wrapper
from invisible_playwright.async_api import TargetClosedError

from ..quiet import swallow

#: What the snapshot and the status say while a request waits.
WAITING = ("the page is waiting on a passkey or security-key prompt of the browser's "
           "own, which no click or key reaches: browser_cancel_passkey cancels it as "
           "a person's Cancel does")

CANCELLED = ("cancelled the passkey request the page was waiting on, as a person "
             "pressing Cancel on its prompt does; the page has been told, and may now "
             "offer another way in")

NOTHING = "no passkey request was waiting on this page: nothing was cancelled"

#: The browser cannot cancel one: the wrapper or the engine is older than the command.
CANNOT = ("this browser cannot cancel a passkey request: it needs an invisible-playwright "
          "with cancel_webauthn_request and an engine with Page.cancelWebAuthnRequest")


async def waiting(page: Any) -> Optional[bool]:
    """Whether `page`'s tab waits on a passkey request; None when this browser
    cannot tell. A closed target is raised: it is the browser being gone."""
    ask = getattr(_wrapper, "webauthn_request_pending", None)
    if ask is None:
        return None
    answer: Optional[bool] = None
    with swallow("an engine without the command, or one that fails to answer, cannot tell",
                 unless=(TargetClosedError,)):
        answer = await ask(page)
    return answer if isinstance(answer, bool) else None


async def cancel(session: Any) -> str:
    """Cancel the passkey request the page a command drives waits on."""
    cancel_request = getattr(_wrapper, "cancel_webauthn_request", None)
    if cancel_request is None:
        raise RuntimeError(CANNOT)
    try:
        cancelled = await cancel_request(session.page())
    except NotImplementedError as exc:
        raise RuntimeError(CANNOT) from exc
    return CANCELLED if cancelled else NOTHING
