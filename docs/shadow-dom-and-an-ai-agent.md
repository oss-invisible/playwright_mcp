---
title: "Shadow DOM and an AI agent: click and read it by selector"
description: "A selector reaches into shadow roots, closed ones included, to click and to read. Whole-page reads leave shadow content out, and that decides how you write the task."
parent: "Using the Agent"
nav_order: 67
---

# Shadow DOM and an AI agent: click and read it by selector

Web components hide their internals in a shadow root. An open one is reachable
from script through `shadowRoot`; a closed one is, by specification, not
reachable at all, and Playwright's own documentation says closed-mode shadow
roots are not supported.

Here is what the tools see on a page with one open and one closed root:

| | open shadow root | closed shadow root |
|---|---|---|
| `browser_read_text` of the whole page | not included | not included |
| `browser_read_text` with a selector inside it | the text | the text |
| `browser_read_html` | not included | not included |
| `browser_snapshot` | **listed, as `#host >> #inner`** | not listed |
| `browser_evaluate` via `shadowRoot` | returns the text | `null` |
| **`browser_click` by selector** | **`clicked #ob`** | **`clicked #cb`** |

The click row was measured on a page whose own log element confirmed it:
`open clicked`, then `closed clicked`. **The button inside a closed shadow root
was clicked by selector, on a boundary the specification says page script cannot
cross.**

## So the shape is: reach by selector, not by browsing

A selector goes through the engine's own element resolution, which is not page
script, so it reaches both kinds of root. That covers clicking, typing and
`browser_read_text` with a selector that points inside.

What it does not cover is discovery. The snapshot lists the controls inside an
open root, each with a selector that names its host and then the control
(`#host >> #inner`, Playwright's own chaining), and lists nothing inside a closed
one. Reading the whole page, as text or as HTML, leaves the content of both out.

That is the practical content of this page:

- **Nothing on the page tells the agent what is inside a closed root.** It needs
  the selector from you.
- **A read of the whole page will not show the result.** Point the read at the
  element that changed, or name something outside the component that should
  change: the light DOM, the URL, a network effect.

In the measurement above the proof was a `<div>` outside the component, which
the component's own handler wrote into.

## How to write a task against a component you cannot read

**For a closed root, find the selector once, by hand.** Open the page in a
browser, inspect the component, and put the selector in the task, one for the
control and one for the text that should change. The agent cannot discover them,
because the snapshot does not list what is inside a closed root. Inside an open
one it can: the snapshot hands out the selector.

**Name what should change afterwards, in the light DOM.** "Click the confirm
control in the date picker, then check that the summary line shows a date." The
second half is the part that makes the run checkable.

**Do not ask the agent to explore inside the component.** It will read the page,
find nothing resembling what you described, and either give up or start clicking
things that are visible. This is a common route to
[clicking the wrong thing](why-did-the-agent-click-the-wrong-thing.md).

## When the selector does not exist either

Some components expose nothing usable from outside: no stable id, no part
attribute, no accessible name in the light DOM. Then the selector rung is gone
too, and what is left is the pointer.

A screenshot, find the control in the picture, click where it is. The same route
the frame case needs, for a different reason: there the document boundary blocks
the selector, here the component's own encapsulation does.
[Clicking by selector or by coordinates](clicking-by-selector-or-by-coordinates.md)
has the trade, and
[what an AI agent can and cannot do inside an iframe](an-agent-and-an-iframe.md)
is the neighbouring case where the selector fails and the pointer works.

## Why this is worth knowing about the engine

Most tooling treats a closed shadow root as a hard stop, and says so. This one
does not, and the measurement above is what that difference looks like in
practice rather than as a claim.

Be precise about what it buys, though, because overstating it would be the sort
of thing this wiki avoids. It buys **reach by selector**, not **discovery**. An
agent that does not know what is inside cannot list it, and a task that assumes
otherwise fails in a way that is hard to read. The page's own scripts gain
nothing from it: for them a closed root stays closed.

## The failure to recognise

An agent told to work with a component inside a shadow root, without a selector,
produces a very characteristic run: it reads the page, reports that the control
is not there, reads again, maybe screenshots, and concludes the page has not
loaded.

It has loaded. The control is there and is on screen. None of the whole-page
reads contain it. If the run says "the element does not appear to exist" about
something you can see with your own eyes, the two candidates are a frame and a
shadow root, and both have their page here.

## Short answers to the questions that lead here

**Can an AI agent interact with shadow DOM?** Yes, including closed roots:
measured, a click by selector into a closed shadow root landed and the
component's handler fired.

**Can it read inside a shadow root?** With a selector that points inside, yes,
with `browser_read_text`, for both kinds. A read of the whole page does not
include it, and the snapshot lists only the controls of open roots. Standard
JavaScript can read an open one and gets `null` for a closed one.

**How do I verify the click worked?** Read the element that should change by
selector, or check something outside the shadow boundary: a change in the visible
page, a URL, a summary line. Name it in the task.

**Why can't the agent find the element?** If it is inside a closed shadow root,
because the snapshot lists what page script can enumerate, and a closed root is
closed to that. Supply the selector yourself.

**What if there is no usable selector?** Screenshot and click by position. That
is the third rung and it exists for exactly this.

**See also:**
[what a page snapshot costs, per control](what-a-page-snapshot-costs.md), for what
the snapshot does contain and what it costs, and
[keeping an AI browser agent out of destructive actions](keeping-an-ai-agent-out-of-destructive-actions.md),
because a control you cannot inspect is one you should be more careful about
clicking, not less.

## Sources

- Measured 2026-09-17 through this project's MCP server over stdio, on a page carrying one open and one closed shadow root, each containing a paragraph and a button, served from `127.0.0.1`. `browser_click` returned `clicked #ob` and `clicked #cb`; a light-DOM log element read back `open clicked` and then `closed clicked`. `browser_evaluate` on the open host's `shadowRoot.textContent` returned the component's text; on the closed host `shadowRoot` was `null`.
- Checked 2026-12-26 in the source: `browser_read_text` resolves its selector with the engine's locator (`mcp/actions.py`), and the wrapper's own test `test_locators_reach_INSIDE_a_closed_shadow_root` reads text out of a closed root, including one nested inside another, while a second test confirms the page still sees nothing.
- Measured 2026-10-02 on firefox-34, on a page whose fields live in open roots, one of them two components deep, beside a closed one: `browser_snapshot` listed `#firstName >> #input` and `#card >> #inner >> #input`, `browser_type` and `browser_click` worked through both, and nothing inside the closed root was listed. A `<select>` inside an open root was listed but could not be set on that engine: its input command refused a node in a shadow tree. From firefox-35 the engine selects through the dropdown's own path, and `browser_select_option` sets that `<select>`.
- [Playwright's own documentation](https://playwright.dev/docs/locators) states that closed-mode shadow roots are not supported, which is the baseline the measurement above is interesting against.

---

*One table and two different limits: what a selector can reach, and what nothing
will tell you exists.*
