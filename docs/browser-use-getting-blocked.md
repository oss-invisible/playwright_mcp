---
title: "browser-use getting blocked: what you can and cannot change"
description: "browser-use 1.0 drives its cloud browser by default or a local Chromium. What you can change in each case, what no setting reaches, and the agent-rhythm tell."
parent: "When the Agent Gets Blocked"
nav_order: 5
---


# browser-use getting blocked: what you can and cannot change

If your browser-use agent works on your laptop and gets challenge pages on a server,
the problem is usually not the agent and not the prompt. It is the browser it drives
and the machine that browser runs on - and only some of that is reachable from
configuration.

This page is the sorted version: which browser `Browser(...)` gives you, which
settings are worth using, what no setting can reach, the tell that is specific to
agent-driven sessions, and the honest answer about swapping in a different engine.
The browser-use specifics below were checked against its 1.0 migration guide and
source on 2026-12-26. Release 1.0 changed the configuration surface, so advice
written for 0.x, including `BrowserProfile`, no longer applies.

## Which browser your agent is actually driving

The first argument of `Browser` picks the setup, and that choice decides whose
machine the site sees.

| Call | What the agent drives |
|---|---|
| `Browser()` | a Browser Use Cloud browser, now the default |
| `Browser('chromium')` | a fresh local Chrome, Chromium or Edge with a temporary profile |
| `Browser('chrome')` | the Chrome you already have open, with your logins |
| `Browser('chrome', profile='Work')` | a new Chrome on a temporary copy of your profile |

The first row is the one to check after upgrading from 0.x, where a bare `Browser()`
started a local Chromium. If your runs now arrive from an address and a machine you
did not choose, this is why. The rest of this page is about the local rows, because
a cloud browser's machine is not yours to configure. The project describes its cloud
browsers as stealth browsers with proxies; whether that holds on your site is a
thing to test, not to assume.

## What you can still change

The options that survived for a local browser are few:

| Option | What it does |
|---|---|
| `executable_path` | which Chromium-family binary to launch |
| `headless` | headless or headed; by default it is headless only without a display |
| `user_data_dir` | a profile directory kept between runs |
| `cdp_url` | attach to a running browser over CDP instead of launching one |

The old launch options `channel`, `args` and `ignore_default_args` now raise, and so
do the window and identity settings such as `user_agent`, `viewport`, locale and
timezone. The migration guide's answer for those is to say it in the task and let
the model send the CDP command itself. A local proxy setting is listed as not there
yet, so changing your exit for a local browser is a job for the network around it.

### Check which binary it picked

Without `executable_path`, the library looks at `BH_CHROME_PATH` and `CHROME_PATH`,
then at an installed Google Chrome, Chromium or Edge, and last at the Chromium that
`browser-use install` downloads. On a laptop that usually means your real Chrome. On
a fresh server it often means the downloaded build, and
[those are not the same browser](https://github.com/oss-invisible/playwright/wiki/chromium-is-not-chrome):
the codec set differs, the branding differs, and a real Chrome install is a far more
common thing to be.

### Give `user_data_dir` a past

Pointing `Browser('chromium', user_data_dir=...)` at a directory you keep is the one
setting that addresses history rather than hardware. An agent starting from an empty
profile is a browser that has never been anywhere, which is
[most of why a fresh browser scores badly](https://github.com/oss-invisible/playwright/wiki/recaptcha-v3-score).
Chrome 136 and later refuse remote debugging on their own default profile, so this
has to be a dedicated directory, and
[what a persistent profile fixes and breaks](https://github.com/oss-invisible/playwright/wiki/persistent-profiles)
applies.

## What no configuration reaches

Everything about the machine. None of the options above changes any of these, and on
a bare server several are true at once:

- **No GPU**, so WebGL reports
  [a software renderer](https://github.com/oss-invisible/playwright/wiki/webgl-renderer-strings).
- **A container font set** that
  [does not match the claimed platform](https://github.com/oss-invisible/playwright/wiki/headless-fonts-differ).
- **No audio device**, so
  [the audio values fall back to defaults](https://github.com/oss-invisible/playwright/wiki/audiocontext-fingerprinting).
- **A screen with no taskbar** and, headless, a fixed 1440x900 window, which is
  [the kind of thing screen checks read](https://github.com/oss-invisible/playwright/wiki/screen-size-headless-tells).
- **Codec support** that
  [describes a slim build rather than a desktop install](https://github.com/oss-invisible/playwright/wiki/codec-fingerprinting).
- **A TLS handshake**
  [decided by the network stack before any page-level setting exists](https://github.com/oss-invisible/playwright/wiki/ja3-ja4-tls-fingerprint).

This is why a task can work on a laptop and be blocked in Docker: the agent is
identical in both places, and the machine is not.
[The container version of the list](https://github.com/oss-invisible/playwright/wiki/playwright-docker-detection)
goes through it in order.

## The tell that is specific to agent-driven sessions

Agent sessions carry one signal ordinary scraping does not: the rhythm of the
think-act loop. The agent reads the page, calls a model, waits, then acts, so its
pauses cluster around model latency rather than reading speed. No browser setting
fixes this, because it is produced above the browser.
[The timing signal has its own page](ai-agent-timing-signal.md).

It also gives you the cheapest diagnostic there is: note *when* the block arrives. A
block at the first page load points at the machine or the address - the lists above.
A block that arrives after a few interactions points at behaviour or volume, and
[an agent's retry loop is usually the volume half](agent-retry-loops-rate-limits.md).

## Can I use a stealth Firefox with browser-use?

No, and it is better to say so plainly than to hand you a workaround that does not
work. browser-use drives its browser over the Chrome DevTools Protocol: the agent
writes Python against raw CDP, and `executable_path` expects a Chromium-family
binary. A Firefox binary there is not a drop-in, because the driver would be
speaking a protocol that browser does not implement.

The route that does accept a different engine is MCP, where the browser is a set of
tools rather than a CDP endpoint. Microsoft's
[Playwright MCP server](https://playwright.dev/docs/getting-started-mcp) takes
`--browser=firefox` (checked 2026-12-26), and [the MCP server](mcp-server.md) goes
further: it ships a Firefox patched at the C++ level as the engine behind its tools,
so an MCP-speaking assistant - Claude Code, Claude Desktop, Cursor - drives a
browser whose fingerprint is set in its own source. Disclosure: that server and this
wiki have the same maintainer.

State the trade fairly, because it is a real one: going to MCP means leaving
browser-use's agent loop and using an MCP-capable agent instead. Which side of the
trade matters depends on where your blocks come from. If they are machine-shaped,
the engine matters and MCP is the door to a different engine. If they are
rhythm-shaped or volume-shaped, no engine swap will save you, in browser-use or
anywhere else.

## Conclusion

First find out which browser you are driving, because a bare `Browser()` is now a
cloud one. For a local browser the configuration fixes two things: which binary
runs, and whether the profile has a past. Everything else divides into two piles.
The machine-level tells are shared with every automation tool and are fixed by
changing the machine or the engine, and neither of those is a browser-use setting.
The agent-rhythm and volume tells are specific to agents and are not fixed by any
fingerprint work at all. One observation - when does the block arrive? - tells you
which pile you are in.

## Short answers to the questions that lead here

**Why is my browser-use agent blocked on a server but not locally?** Usually because
the server has no GPU, few fonts, no audio device and a default screen, and the agent
is identical in both places. The machine changed, not the code.

**Can I set a custom browser in browser-use?** Yes: `executable_path` on
`Browser('chromium')`, and it expects a Chromium-family binary. The default already
prefers an installed Chrome over the downloaded Chromium.

**Is BrowserProfile still there?** No. In 1.0 importing `BrowserProfile` raises; the
options that survived are arguments of `Browser(...)`.

**Can I use a stealth Firefox with browser-use?** No. It drives over CDP. The route
that accepts a different engine is MCP, with a different agent on top.

**Does a persistent profile help?** Yes, more than most settings, because it is the
only one that gives the browser a history. Read the traps first.

**Does adding a proxy fix it?** It changes where you come from, and that is all. If
the browser is announcing a server through its GPU, fonts and screen, the address
was not the problem.

## Sources

- browser-use on its main branch, retrieved 2026-12-26, latest release 1.0.12:
  MIGRATING.md, https://github.com/browser-use/browser-use/blob/main/MIGRATING.md
  (the four `Browser` setups, the options that raise, proxy and profile rules) and
  README.md, https://github.com/browser-use/browser-use/blob/main/README.md, with
  `browser_use/browser/local.py` for the binary lookup order and the headless window.
- [Playwright's MCP documentation](https://playwright.dev/docs/getting-started-mcp),
  retrieved 2026-12-26, which lists `firefox` among the supported `--browser`
  values.
- The machine-level surfaces are each documented on their own engine-wiki page,
  linked inline above.

**See also:** [the timing signal AI agents give off](ai-agent-timing-signal.md) and
[agent retry loops and rate limits](agent-retry-loops-rate-limits.md) for the two
agent-specific tells, [why does my AI agent get blocked?](why-does-my-ai-agent-get-blocked.md)
for the order to check things in, and [browser-use alternatives](browser-use-alternatives.md)
for the wider landscape.

---

*Written while maintaining [invisible_playwright_mcp](https://github.com/oss-invisible/playwright_mcp), which runs
on the patched-Firefox engine described above. This page says that engine does not
fit browser-use, because it does not, and a guide claiming otherwise would waste
your afternoon.*
