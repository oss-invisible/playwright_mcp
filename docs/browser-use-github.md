---
title: "browser-use on GitHub: what the repo actually gives you"
description: "The repo is github.com/browser-use/browser-use, MIT, about 124k stars. What you get when you clone it, the three ways it ships, and what its config does not reach."
parent: "Alternatives and Comparisons"
nav_order: 31
---

# browser-use on GitHub: what the repo actually gives you

If you came here looking for the repository, it is
**[github.com/browser-use/browser-use](https://github.com/browser-use/browser-use)** -
MIT licensed, Python, 124,400 stars when read on 2026-12-26, described by its
own authors as "Stealth browser infrastructure for AI agents." Go there; that is the primary
source and this page does not try to replace it.

What this page adds is the part a repository landing page does not tell you:
what you are agreeing to when you clone it, which of its three shipping paths
you are actually choosing, and which problems its configuration surface can and
cannot reach. Written by people who maintain a competing project, which is
disclosed here rather than at the bottom.

## What you get, concretely

**Requirements**, from the README: Python 3.11 or newer (the quickstart creates
a 3.12 project) and an API key for a model. The README's own path gets a key at
Browser Use Cloud; Anthropic and Google models work with their own keys, and so
does any model string that Pydantic AI accepts. Installation is `uv add
browser-use`, or `uv venv` followed by `uv pip install browser-use`. Version 1.0 changed how
the library works (the model writes Python against raw CDP), so a tutorial
written for 0.x will not match; the repository's `MIGRATING.md` lists what moved.

**Three shipping paths, and they are not equivalent.** The README presents the
project as a hosted cloud service, a CLI, and a Python library. The library is
the MIT-licensed thing in the repository; Browser Use Cloud is a commercial
product at `cloud.browser-use.com` with its own API key. Which one you are
reading about matters, because most tutorials blur them, and the
[free-tier question](what-is-free-in-the-agent-stack.md) is a different answer
for each.

**Topics the project claims for itself** include ai-agents, browser-agent,
browser-automation, cdp, stealth-browser and, still, playwright, although since
1.0 the library drives the browser over CDP instead of through Playwright. The
Chromium-family browser and the protocol are what matter for detection, and they
come up again under the configuration heading below.

## The growth, which is a real input to "should I depend on this"

One number this wiki can offer that the repository page cannot, because it
requires having looked more than once: **this project recorded 112,000 stars on
2026-09-03, 114,000 on 2026-09-10 and 124,400 on 2026-12-26**, from our own dated
readings. For a dependency decision that is the useful shape of the signal rather
than the absolute: this is not a project that is quietly stalling, and the
ecosystem risk is the opposite one, which is a fast-moving surface you will be
upgrading against - 1.0 is the example.

## What the configuration reaches, and what it does not

The README is candid in a way worth quoting, because a lot of derivative
content is not: it states that **no browser configuration guarantees that every
CAPTCHA can be avoided or solved**, right after saying that Browser Use Cloud
browsers solve CAPTCHAs automatically, and its profile-sync guide describes
uploading cookies from a local Chrome profile to a cloud browser.

That first sentence is the honest version of the thing people arrive at this
repo hoping for, and it matches what we found reading the project's own
configuration code rather than its documentation. The detailed reading is on
its own page here -
[what browser-use configuration can and cannot change](browser-use-getting-blocked.md) -
and the short version is that the levers it exposes are real (your installed
Chrome with `Browser('chrome')`, a dedicated profile with actual history) while
the layer underneath is a Chromium-family browser driven over CDP, which no
setting in the repository reaches.

That is not a criticism of the project. It is a scope statement, and it is the
same scope statement that applies to every agent framework in this category:
the agent is the part they built, the browser is a dependency they inherited.
[Why an agent gets blocked](why-does-my-ai-agent-get-blocked.md) separates
those two layers properly, and it usually turns out the address and the pacing
matter more than either.

## Where to go from here

- **You want the repo.** The link is in the first paragraph. Nothing below it
  is a substitute.
- **You want to know if it fits your problem.**
  [Choosing an AI browser agent](best-ai-browser-agent.md) is the decision
  framework across the field.
- **You are on it and something is being blocked.**
  [browser-use getting blocked](browser-use-getting-blocked.md), which reads
  the configuration surface rather than guessing at it.
- **You want to know what else exists.**
  [browser-use alternatives](browser-use-alternatives.md), which opens by
  saying browser-use is good and means it.
- **You want the whole open-source layer, not just this project.**
  [Open-source agentic browsers](agentic-browser-open-source.md).

## Short answers to the questions that lead here

**Where is the browser-use GitHub repo?**
[github.com/browser-use/browser-use](https://github.com/browser-use/browser-use).

**Is browser-use free?** The MIT-licensed library in the repository is. Browser
Use Cloud is a separate commercial product, and your model tokens are billed by
whichever provider you point it at either way; the numbers are on
[what Browser Use costs](browser-use-pricing.md).

**What Python version does browser-use need?** 3.11 or newer; the README's
quickstart uses 3.12.

**Does browser-use need an API key?** For a model, yes. The quickstart uses a
Browser Use Cloud key; Anthropic, Google and other providers work with their own
keys, and `Browser('chromium')` or `Browser('chrome')` keeps the browser on your
machine.

**Does browser-use solve captchas?** Its README says Browser Use Cloud browsers
do, and also that no browser configuration guarantees that every CAPTCHA can be
avoided or solved.
[Can an AI agent solve a captcha](can-an-ai-agent-solve-a-captcha.md) is the
category-level version.

**Is browser-use maintained?** Actively, on the evidence of the star readings
above and of 1.0.12, released on 2026-12-08.

## Sources

- [github.com/browser-use/browser-use](https://github.com/browser-use/browser-use), retrieved 2026-12-26: licence, star count, description, topics, requirements, install command, the three shipping paths, the CAPTCHA caveat and `MIGRATING.md`.
- browser-harness, profile-sync guide, <https://github.com/browser-use/browser-harness/blob/main/interaction-skills/profile-sync.md>, retrieved 2026-12-26.
- This wiki's own reading of the project's configuration code, written up in [browser-use getting blocked](browser-use-getting-blocked.md).
- Our own dated star readings, 2026-09-03, 2026-09-10 and 2026-12-26.

---

*Written while maintaining [invisible_playwright_mcp](https://github.com/oss-invisible/playwright_mcp), which
competes with the project this page is about. That is why the repository's own
link is the first thing on the page and why the section on what its
configuration cannot reach ends by saying the same limit applies to every
framework in the category, ours included.*
