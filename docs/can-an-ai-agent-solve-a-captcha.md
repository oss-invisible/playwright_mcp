---
title: "Can an AI agent solve a captcha? The honest answer"
description: "Usually no, and not because the model is not smart enough. Many challenges ask no question at all. What the decision reads, and the three routes that work."
parent: "When the Agent Gets Blocked"
nav_order: 9
---

# Can an AI agent solve a captcha?

**Usually no, and the reason is not that the model is not smart enough.** A
modern challenge is usually not a puzzle waiting to be answered. It is a
judgement about your session, and often it shows nothing to read at all.

This page is the honest version of a question that has a lot of dishonest
answers, including in this product category.

## The intuition, and where it breaks

The intuition is reasonable: models can read distorted text and identify traffic
lights, therefore an agent should be able to click through. Three things break
it.

**Many challenges do not ask a question.** reCAPTCHA v3 shows nothing and
returns the site a score between 0.0 and 1.0. Cloudflare's Turnstile runs its
checks in the browser; in its recommended mode it asks for a checkbox only when
the visitor looks risky, and never for images or text. There is nothing to look
at, so vision is irrelevant.

**When there is a puzzle, answering it is not the transaction.** The site does
not accept your answer. It accepts a token, issued by the challenge provider's
client-side code, which can take into account how the answer was produced. A
right answer with no token is no answer.

**The challenge is often a symptom.** Being shown one can mean that something
about the session already looked unusual, and the same something is likely to be
true on the next page. Solving instances of a symptom is an endless job.

There are narrow exceptions. Old-style text-in-an-image challenges on small
sites are readable, and some accessibility paths exist for reasons that have
nothing to do with automation. Neither covers the scored challenges above.

## What the decision is made of

The providers do not publish how much each input counts. What a page or a server
can see about a session falls into four groups:

- **Where the request came from.** Address type and reputation. A cloud host is
  a category, not a detail.
- **How the connection looks underneath.** Handshake and protocol-level
  properties that differ between a real browser build and a scripted client.
- **What the browser reports.** Automation flags, and whether the reported
  properties agree with each other.
- **How the interaction went.** Pointer paths, timing, whether the form was
  filled faster than a person can read it.

The first changes with the network you go out through, the second and third with
the browser you drive, and the fourth with how the agent behaves. None of them
changes because the model is clever.

## The three routes that work

**Remove the reason.** A better address, slower and less regular pacing, a
browser that is not a stock automation build. Which one matters depends on your
case, so find out before changing anything:
[why an agent gets blocked](why-does-my-ai-agent-get-blocked.md) has the
procedure.

**Use the sanctioned route.** Many sites people fight have an API, a feed or an
export. Faster to build, stable, and permitted. This is the answer that feels
like losing and is usually correct.

**Put a person in the loop, once.** For an occasional interactive flow: solve it
by hand in a visible window, keep the session, and let the agent continue from
there. With this server that means running headed (`STEALTHFOX_HEADLESS=0`) and
passing a `profile` to `browser_open`, so the cookies are still there next time.
Playwright MCP keeps a persistent profile by default, and for its isolated
sessions it takes a saved state through `--storage-state`.

## What this project does, and does not

[invisible_playwright_mcp](https://github.com/oss-invisible/playwright_mcp) drives a Firefox patched at the C++
source. That changes what a page can observe about the browser, which is only
part of what is listed above. **It does not solve captchas, and we do not claim
non-detection.**

We are explicit because several tools in this category are not. A repository
description promising a proven bypass of a named challenge product, or an AI
solver for another, is a claim; we have not verified those and do not repeat
them. [Stealth MCP servers compared](stealth-mcp-servers-compared.md) names them
with that caveat attached.

The practical cost of the overpromise falls on the reader: someone whose real
problem is a datacenter address installs a tool sold on defeating challenges,
and it does not work, because the tool was never addressing their cause.

## Short answers to the questions that lead here

**Can an AI agent bypass a captcha?** Not as a capability. It can avoid
triggering one, which is a different and more achievable thing.

**Can an AI agent pass a captcha?** Sometimes, when the challenge is scoring a
session that looks fine. That is passing by not being suspicious, not by solving.

**Does browser-use or Playwright MCP solve captchas?** browser-use advertises
CAPTCHA solving for its hosted cloud browser, a paid service, and offers the
switch only there; we have not tested it. The README of Playwright MCP does not
mention captchas.

**Are there tools that solve them?** Paid services exist that route challenges
to human workers or specialised models. They are outside what this project does
and outside what it will advise on.

**Why do I get a captcha when I use an agent but not by hand?** Fresh session,
different address, and machine-speed interaction. Usually all three.

**Is it against the rules to get around one?** A challenge is a site saying it
does not want this traffic. The site's terms are the place that answers this,
and the sanctioned route usually exists.

**See also:** [Playwright MCP and captchas](playwright-mcp-and-captchas.md),
[Cloudflare and a browser MCP server](cloudflare-and-playwright-mcp.md), and
[when the agent gets blocked](guides-when-the-agent-gets-blocked.md).

## Sources

- [reCAPTCHA v3](https://developers.google.com/recaptcha/docs/v3) and [Turnstile widget modes](https://developers.cloudflare.com/turnstile/concepts/widget/), read 2026-12-26.
- [browser-use](https://github.com/browser-use/browser-use) and [Playwright MCP](https://github.com/microsoft/playwright-mcp) READMEs, read 2026-12-26.
- The engine wiki's explainers on the individual challenge products, written to describe how they work rather than how to defeat them.

---

*Written while maintaining [invisible_playwright_mcp](https://github.com/oss-invisible/playwright_mcp),
in a category where claiming to defeat challenges is normal marketing. It does
not solve captchas.*
