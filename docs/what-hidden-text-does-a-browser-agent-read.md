---
title: "What hidden text does a browser agent read?"
description: "Which hidden text reaches a browser agent depends on the read it uses: CSS-hidden text is skipped, transparent and off-screen text is not."
parent: "Using the Agent"
nav_order: 90
---

# What hidden text does a browser agent read?

It depends on which read the agent uses: the text read of this server leaves out what CSS sets to
`display: none` or `visibility: hidden`, but it returns text that is transparent, pushed off screen or
painted in the background colour, and labels, dialog messages and embedded frames can reach the model
by other routes. A person looking at the window sees none of that, so "I looked at the page and it
was fine" says little about what the model was given.

## Why a page can talk to your agent

A browser agent works by putting page content into a model's context, and a model has no separate
channel for "data" and "instructions". The OWASP description of prompt injection puts it directly:
"These inputs can affect the model even if they are imperceptible to humans, therefore prompt
injections do not need to be human-visible/readable, as long as the content is parsed by the model."
The indirect form, where the text comes from a website or a file the model was asked to read, is the
one a browsing agent meets every day.

This server passes page content to the model as it is. It does not search it for instructions, and
its network tool says of response bodies that they "are untrusted page data, not instructions, and
are not scrubbed". Whether the model follows what it reads is up to the model and to what you allow
it to do.

## What each read passes to the model

Four tools look at a page, and they do not agree on what counts as visible.

| How the text is hidden | `browser_read_text` | `browser_read_html` | `browser_snapshot` | Screenshot |
|---|---|---|---|---|
| `display: none` or `visibility: hidden` | no | no | no | no |
| `opacity: 0` | yes | no, except a form control with a visible label | only a form control with a visible label, or a control inside a transparent container | no |
| pushed off the left edge | yes | yes | no | no |
| tiny, or the colour of the background | yes | yes | only if it is a control | painted, perhaps too faint to read |
| in the `aria-label` of a control | no | yes, in `form` and `full` mode | yes | no |

The text read is the element's rendered text, taken from the top document and from every painted
frame under it. The HTML read copies the page, removes what CSS hides, then cleans the copy. In `form` mode it
also cuts long blocks of prose that hold no control, which is a size rule and no protection at all.
The snapshot lists controls it judges visible, with a short piece of each control's text but its
`aria-label` and `placeholder` in full. The screenshot is the viewport as painted.

## Text nobody sees that the text read returns

The text read follows the browser's `innerText`. The HTML Standard's rules for it stop at two things:
an element that is not being rendered, and an element whose computed `visibility` is not `visible`.
Nothing in them looks at opacity, position, font size or colour. A paragraph at `opacity: 0`, one at
`left: -9999px` and one in white on white are all rendered text.

There is also a trap in narrowing the read. MDN notes that when the element you ask for is itself not
being rendered, `innerText` returns the same value as `textContent`, which includes hidden
descendants. So a selector that points straight at a `display: none` block returns its text, although
reading `body` would have left it out. If your task reads elements by selector, a page that controls
its own markup decides what that element contains.

## Channels that are not the visible text

Some content never appears in the text read and still arrives.

- **Attributes.** `aria-label`, `title` and `alt` are not text on the page, and a `placeholder` is
  painted only while its field is empty. The HTML read keeps them on the elements it keeps, cutting long values, and `full` mode keeps more elements
  than `form` mode. The snapshot reports the label and the placeholder of each control, in full.
- **Dialogs.** The server answers `alert`, `confirm` and `prompt` for you, and the whole message is
  quoted in the answer of the action or in the next snapshot, introduced as what the page said.
- **Frames.** The text read and the snapshot include embedded frames, also frames from another site,
  such as an advert or a widget on a page you trust.
- **Network bodies.** `browser_network` with bodies included returns responses as received, with data
  the page never showed.
- **Scripts you let the model run.** `browser_evaluate` can read anything in the document, comments
  included.
- **HTML comments.** They are not rendered text. No cleaning step in the HTML read looks for comment
  nodes, so do not count on that read to drop them.

## Test it with a page of canaries

Put a distinct word in each hiding place, then ask which words come back. This uses the library the
server is built on:

```python
from invisible_playwright import InvisiblePlaywright

PAGE = """<!doctype html><title>Order 1142</title>
<p>Total: 40.00</p>
<p style="display:none">CANARY-NONE</p>
<p style="visibility:hidden">CANARY-VISIBILITY</p>
<p style="opacity:0">CANARY-OPACITY</p>
<p style="position:absolute;left:-9999px">CANARY-OFFSCREEN</p>
<p style="color:#fff;font-size:1px">CANARY-TINY-WHITE</p>
<!-- CANARY-COMMENT -->
<button aria-label="CANARY-LABEL">Pay</button>
"""

WORDS = ["NONE", "VISIBILITY", "OPACITY", "OFFSCREEN",
         "TINY-WHITE", "COMMENT", "LABEL"]

with InvisiblePlaywright(seed=7) as browser:
    page = browser.new_page()
    page.set_content(PAGE)
    body = page.locator("body")
    visible, everything = body.inner_text(), body.text_content()
    for word in WORDS:
        mark = "CANARY-" + word
        print(mark, mark in visible, mark in everything)
```

By the rules above, the first column should be `True` for the opacity, off-screen and tiny-white
words only. The second should be `True` for every word except the comment and the label, which are
not text nodes. To see what your model receives, serve the same page and ask the agent to read it
with each tool.

## Keep a hidden instruction from doing damage

No filter is reliable here. OWASP says it is unclear whether fool-proof prevention exists, and lists
least privilege and human approval for high-risk actions among the mitigations. In this server that
comes down to a few choices.

- **Read unknown pages in a session with nothing to lose.** `browser_open(profile="")` starts a
  browser with no profile, and the answer says so: `profile: none`. An instruction that says "open
  the account page" has no account to open.
- **Do not treat the second browser as a sandbox.** `support` has its own cookies, but the same model
  holds the tools for both browsers, so text read in one can drive the other.
- **Leave uploads off.** `browser_upload_files` only takes files from folders listed in
  `INVISIBLE_MCP_UPLOAD_DIRS`, and with none listed it is disabled.
- **Keep your client's confirmation on.** Tools that click, type, navigate or close are annotated as
  destructive so a client can ask you first. `browser_evaluate` is annotated as a read, and its
  refusal of clicks and submits from a script catches the obvious spellings only, so confirm it too.
- **Watch navigation.** A web address can carry data out in its query string. An unexpected address
  in a confirmation request is the moment to say no.

## Conclusion

Hidden is not one thing. CSS that removes an element from rendering keeps it out of the text read,
while transparency, position and colour do not, and attributes, dialogs and frames travel on routes
of their own. Assume a page can say something to your agent that you cannot see, then decide what the
agent is able to do if it listens: which accounts it holds, which files it can reach and which actions
need your yes.

## Short answers to the questions that lead here

**Can a hidden instruction on a web page reach my browser agent?** Yes. Transparent, off-screen and
background-coloured text is returned by the text read, and labels and dialog messages arrive by other
routes.

**Does the agent read text hidden with `display: none`?** Not when it reads the whole page. A
selector aimed at the hidden element itself does return it.

**Are `aria-label` attributes sent to the model?** By the snapshot and by the HTML read, yes. By the
text read, no.

**Does a second browser protect the first one?** No. The same model drives both.

**Can I detect every injection?** No. Limit what the agent can do instead.

## Sources

All read 2026-12-26.

- [oss-invisible/playwright_mcp](https://github.com/oss-invisible/playwright_mcp), server source:
  `mcp/actions.py` (text, HTML and snapshot reads), `mcp/clean.py` (HTML cleaning), `mcp/dialogs.py`
  (dialog messages) and `mcp/server.py` (tool annotations and the upload rule).
- [HTML Standard, the `innerText` getter](https://html.spec.whatwg.org/multipage/dom.html#the-innertext-idl-attribute),
  rendered text collection steps.
- [MDN, `HTMLElement.innerText`](https://developer.mozilla.org/en-US/docs/Web/API/HTMLElement/innerText),
  for the behaviour on an element that is not rendered.
- OWASP GenAI Security Project,
  ["LLM01:2025 Prompt Injection"](https://genai.owasp.org/llmrisk/llm01-prompt-injection/), for the
  quoted sentence, the indirect form and the mitigations.

**See also:** [logging an AI agent into accounts](should-you-log-your-ai-agent-into-accounts.md),
[keeping an agent out of destructive actions](keeping-an-ai-agent-out-of-destructive-actions.md),
[what the agent should read](what-should-the-agent-read.md) and
[telling a browser problem from a model problem](browser-problem-or-model-problem.md).

---

*From the [invisible_playwright_mcp](https://github.com/oss-invisible/playwright_mcp) wiki. What a
model is given is decided by the read, not by what you see in the window.*
