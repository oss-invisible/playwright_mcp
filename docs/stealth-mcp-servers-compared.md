---
title: "Stealth MCP servers compared: Camoufox, nodriver, Patchright"
description: "The MCP servers built on stealth engines and drivers rather than a stock automation build: what each one really changes, and which claims we could not verify."
parent: "Alternatives and Comparisons"
nav_order: 27
---

# Stealth MCP servers compared

Most browser MCP servers drive a stock automation build. A small, young cluster
does not: wrappers around Camoufox, nodriver and Patchright, plus this project.
This page is what separates them, and it starts with the disclosure, because
one of the entries is ours and because two of the others make claims we could
not check.

## What the engines are, before the wrappers

The wrapper is thin. What you are choosing is the engine.

**Camoufox** is a Firefox fork with anti-fingerprinting work done in the C++
source and driven over Juggler rather than CDP. Around 15k stars on
2026-12-26, and actively pushed. The
significant property is where the changes live: in the engine, so a page cannot
observe the patching the way it can observe a script that rewrites properties.

**nodriver** is the successor line to undetected-chromedriver: Chromium, driven
over CDP directly with no WebDriver layer. Around 5.2k stars on 2026-12-26,
last pushed in October 2026.

**Patchright** is a patched Playwright driver: same API you know, with the
best-known Playwright tells removed. Around 5.5k stars, last pushed in December 2026.
It is the smallest change of the three and the easiest to adopt, because your
existing code keeps working.

**This project's engine** is
[invisible-playwright](https://github.com/oss-invisible/playwright), a
Firefox patched at the C++ source with the identity derived from a seed, so two
runs with the same seed present the same browser.

Camoufox and this engine are the same family of idea and are genuine
alternatives to each other. nodriver and Patchright are the Chromium answer to
the same question.

## The wrappers

**mcp-camoufox** exposes Camoufox over MCP with a large tool surface, installed
through npx. **mcp-stealth-chrome** wraps nodriver together with a TLS-spoofing
HTTP client. **patchright-mcp-lite** is the opposite design: four tools, one
job, last pushed in May 2025. **invisible_playwright_mcp** is ours, and the server ships inside the same package as the
interface: [the MCP server](mcp-server.md) has the config block.

Tool count is the axis these wrappers advertise on and it is the least useful
one. A hundred tools is a hundred descriptions in the model's context on every
turn, and a larger set to choose wrongly from. What matters is whether the model
can read state without scripting, reach what selectors cannot, and fall back to
JavaScript for the remainder. [How the tools are shaped](mcp-tool-design.md)
argues that in full.

## The claims we could not verify

Two of these projects publish their own test tables against public demo pages
for challenge widgets: clicking a Cloudflare Turnstile checkbox and, in
mcp-stealth-chrome, solving reCAPTCHA image challenges with a vision tool. Their
READMEs say how narrow those results are (test keys, one machine, one IP). We
have not run them and do not repeat them as fact.

We are explicit about this because the same restraint applies to us in the other
direction: **invisible_playwright_mcp does not solve captchas and does not promise
non-detection.** A patched engine changes what the browser looks like. It does
not read a challenge for you, it does not repair a datacenter IP's reputation,
and it does not slow down an agent that is clicking faster than a person could.
[Can an AI agent solve a captcha](can-an-ai-agent-solve-a-captcha.md) is the
longer answer, and it is the same answer we would give about anyone's tool.

If you are evaluating any server in this category, the useful test is not
reading claims. It is running the same page through two of them from the same
IP, and this wiki's engine documents
[how to test that yourself](https://github.com/oss-invisible/playwright/wiki/how-to-test-bot-detection).

## Choosing

- **You are already on Playwright and want the obvious tells gone:**
  Patchright, because your code does not change.
- **You want Firefox with engine-level work and a mature project:** Camoufox,
  or ours. Camoufox has the larger community; ours has seed-derived identity and
  the agent interface in the same package.
- **You are committed to Chromium and want no WebDriver layer:** nodriver.
- **You want the smallest thing that works:** patchright-mcp-lite.
- **Your problem is not the browser:** none of these. Read
  [why an agent gets blocked](why-does-my-ai-agent-get-blocked.md) and check the
  IP, the pacing and the rate limit first. That is the majority case, and this
  entire page is about the minority one.

## Short answers to the questions that lead here

**What is a stealth browser MCP server?** An MCP server whose browser is a
modified engine, or is driven by a stealth driver, rather than a stock automation
build, so what a page can observe
about the browser differs.

**Is there a Camoufox MCP server?** Yes, as a community wrapper. Camoufox itself
is the engine, not the server.

**Does a stealth MCP server get past Cloudflare?** Not as a property of being a
stealth MCP server. [Cloudflare and Playwright MCP](cloudflare-and-playwright-mcp.md)
goes through what a challenge is actually reading.

**Is Patchright the same as playwright-stealth?** No. playwright-stealth patches
the page with injected JavaScript; Patchright patches the driver. The engine
wiki has the distinction in detail.

**Which one is safest to depend on?** Judge by push date and issue tempo, not by
star count. The figures above are dated for that reason, and
[MCP servers on GitHub](mcp-servers-on-github.md) is the same judgement applied
to any listing rather than to this one category.

**Is a stealth server even the category I want?** Only if the site recognising
the browser is your actual complaint.
[How to choose among MCP servers](best-mcp-servers.md) puts this category next
to the others first, which is the cheaper question to answer.

**See also:** [Choosing an MCP server for browser automation](best-mcp-server-for-browser-automation.md),
[Playwright MCP alternatives](playwright-mcp-alternative.md), and
[open-source agentic browsers](agentic-browser-open-source.md).

## Sources

- [RobithYusuf/mcp-camoufox](https://github.com/RobithYusuf/mcp-camoufox) and [RobithYusuf/mcp-stealth-chrome](https://github.com/RobithYusuf/mcp-stealth-chrome), READMEs read 2026-12-26, for the wrappers, their tool counts and their own test tables.
- [patchright-mcp-lite](https://glama.ai/mcp/servers/dylangroos/patchright-mcp-lite) and its [repository](https://github.com/dylangroos/patchright-mcp-lite), read 2026-12-26.
- Star counts and last-push dates from the GitHub API on 2026-12-26: [daijro/camoufox](https://github.com/daijro/camoufox), [ultrafunkamsterdam/nodriver](https://github.com/ultrafunkamsterdam/nodriver), [Kaliiiiiiiiii-Vinyzu/patchright](https://github.com/Kaliiiiiiiiii-Vinyzu/patchright).
- [invisible-playwright](https://github.com/oss-invisible/playwright), this project's engine.

---

*Written while maintaining one of the servers listed. The section naming the
unverified claims applies to us first: the paragraph saying what invisible_playwright_mcp does not
do is there so the rest of the page can be read as description rather than
advertising.*
