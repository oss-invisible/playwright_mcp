---
title: "Playwright MCP and captchas: what actually gets you past"
description: "A model reading the image is not the answer, because many challenges show nothing to read. Why that is, and the three routes that do work."
parent: "When the Agent Gets Blocked"
nav_order: 7
---

# Playwright MCP and captchas

An agent driving a browser meets a challenge and stops. The obvious next thought
is that a vision model could just read it. That thought is wrong for reasons
worth knowing, and the useful routes past a challenge are not the ones people
try first.

## Why a model reading the image is not the answer

**Many modern challenges are not an image test.** reCAPTCHA v3 shows nothing and
returns the site a score. Turnstile in its managed mode asks for a checkbox only
when the visitor looks risky, and never for images or text. Both judge the
visitor from signals collected in the browser and on the server, and their
makers do not publish the recipe. A model with perfect vision has nothing to
look at.

**When there is a visible puzzle, the puzzle is the smallest part.** The token
the server accepts is produced by client-side code that can observe the
interaction that produced it. Getting the right answer to the question is not
the same as
having the token issued, which is why "the model can read the letters" does not
translate into a working session.

**And the challenge is often the symptom.** A challenge shown to you and not to
your colleague on the same site usually says something about your address, your
browser or your pacing. Solving it changes none of them, so it comes back.

## What actually gets you past one

**Fix what triggered it.** Three levers, checked in this order:

- **The address.** A datacenter address is pre-judged.
  [Playwright MCP with a proxy](playwright-mcp-with-a-proxy.md) covers the
  routing and the three leaks that survive it.
- **The pacing.** Forty pages in forty seconds is not a person.
- **The browser.** A stock automation build has observable properties that a
  hand-driven browser does not. This is the axis where engine-modified servers
  differ, and it comes last because the other two are cheaper to test:
  [why an agent gets blocked](why-does-my-ai-agent-get-blocked.md).

**Use the sanctioned door.** Many of the sites people fight have an API, a data
export, or a documented feed. It is faster, it does not break next month, and it
is allowed. It can feel like giving up, and it is often the correct answer.

**Hand the challenge to a person.** If the flow is interactive and occasional,
a visible browser where you solve it yourself, once, and then keep the session,
is entirely legitimate. With this server that is a `profile` passed to
`browser_open` and `STEALTHFOX_HEADLESS=0`; Microsoft's server keeps a
persistent profile by default, and its isolated sessions can start from a file
through `--storage-state`. The session has to stay in the same browser on the
same machine and address, for the reasons in
[Cloudflare and a browser MCP server](cloudflare-and-playwright-mcp.md).

## What this project does not do

**invisible_playwright_mcp does not solve captchas, and does not promise non-detection.** The
engine is a Firefox patched at the C++ source, which changes what a page can
observe about the browser. It does not read a challenge, does not fetch a token,
and does not repair an address's reputation or an agent's rhythm.

We say this plainly because the category does not. Some MCP servers in this
space advertise a bypass of a named challenge product or an AI solver as a
headline feature. Those may work; we have not verified them and we do not repeat
them as fact. [Stealth MCP servers compared](stealth-mcp-servers-compared.md)
names them with the same caveat.

The reason for the restraint is not only honesty. A tool that promises to defeat
a challenge attracts people whose actual problem is an address, and it fails
them, loudly, in a way that is nobody's fault but the promise's.

## Short answers to the questions that lead here

**Can Playwright MCP solve a captcha?** It has no feature for it. It can drive a
browser to a page that has one.

**Can a vision model solve it?** Sometimes it can answer the visible puzzle.
That is usually not what the site is measuring, and it is not what issues the
token.

**Why do I get a challenge every time and my browser does not?** A different
profile and history, possibly a different address, and actions at machine speed.

**Is there an MCP server that gets past Cloudflare?** Some claim it. Treat a
claim as a claim, and read
[Cloudflare and Playwright MCP](cloudflare-and-playwright-mcp.md) for what the
challenge is reading.

**Is it legal to bypass a captcha?** Depends where you are and what the site's
terms say, and it is a question for the site's terms rather than for us. The
practical answer is that a challenge is a site telling you it does not want this
traffic, and there is usually a sanctioned route that does not involve arguing
with it.

**See also:** [can an AI agent solve a captcha](can-an-ai-agent-solve-a-captcha.md)
for the category-level answer,
[Playwright MCP session getting blocked](playwright-mcp-blocked.md) for
attributing the failure, and
[when the agent gets blocked](guides-when-the-agent-gets-blocked.md).

## Sources

- [microsoft/playwright-mcp](https://github.com/microsoft/playwright-mcp), retrieved 2026-12-26, for `--storage-state` and the persistent profile.
- [reCAPTCHA v3](https://developers.google.com/recaptcha/docs/v3) and [Turnstile widget modes](https://developers.cloudflare.com/turnstile/concepts/widget/), read 2026-12-26.
- The engine wiki's explainers on the challenge products, which describe the mechanisms rather than defeating them.

---

*Written while maintaining [invisible_playwright_mcp](https://github.com/oss-invisible/playwright_mcp).
The section saying what it does not do is the point of the page, not a
disclaimer at the bottom of it.*
