---
title: "Playwright MCP: browser is already in use, and the fix"
description: "The error means a profile directory is locked, not that a browser is running. The four ways a lock survives, and how to tell stale from a real client."
parent: "Using the Agent"
nav_order: 32
---

# Playwright MCP: browser is already in use

The message reads roughly:

```text
Browser is already in use for /path/to/mcp-chrome, use --isolated to run
multiple instances of the same browser
```

**It is a lock on a profile directory, not a statement about a running
browser.** A persistent profile can only be opened by one browser instance at a
time, and Playwright MCP defaults to a persistent profile, one directory per
browser channel and workspace (`mcp-{channel}-{workspace-hash}`). Anything that
took that lock and did not give it back produces this, including a process that is
no longer alive.

Microsoft's own documentation states the constraint directly: a persistent
profile can only be used by one browser instance at a time, so concurrent MCP
clients sharing the same workspace will conflict.

## The four ways you get here

**A second client.** You have the server registered in two places - your editor
and a terminal assistant, say - and both are alive. Both want the same profile.
This is the case the error is actually written for, and it is most common in an
editor: [a browser MCP server in GitHub Copilot](playwright-mcp-in-github-copilot.md)
covers why.

**A previous run that was killed.** The session ended by something other than a
clean close, so the lock file outlived the process. Nothing is running and the
error still fires. This is the most common one and the most confusing, because
your process list is empty.

**A close that did not reset the server's own state.** Reported against the
upstream server: after `browser_close`, the internal "in use" flag was not always
cleared, so the next navigate failed with the same message even though the browser
was gone. The report is closed as completed; on an older release, restarting the
MCP server clears it.

**An install that half-started a browser.** Older releases had a `browser_install`
tool that could leave an instance holding the profile without being usable, so the
server's idea of the state and the actual state disagreed. The current tool list
has no such tool, and that report is closed too.

## Fixing it

**If you want concurrent clients, use `--isolated`.** The profile lives in
memory for the session and nothing is shared, so two clients stop fighting. The
cost is that you start logged out every time, which for exploration is usually
what you wanted anyway.

**If you want the profile, give each client its own.** Choosing this
deliberately rather than by accident is the second of the four decisions in
[Playwright MCP best practices](playwright-mcp-best-practices.md).
`--user-data-dir <path>` with a different path per client. You keep persistence and lose the collision.
Note that this is a command-line option on the server, so if your client only
lets you register a command with no arguments, you may not be able to reach it
without editing the config block by hand.

**If nothing is running, restart the server.** In an editor or a chat client
that means reloading the MCP connection, not just closing the tab. That clears
the in-memory flag from the third case above; if the message persists after a
genuine restart, the lock is on disk and the profile directory is the thing to
look at.

**Before deleting anything, check whether a browser really is alive.** A stale
lock and a live second client look identical in the error text and need opposite
fixes. Deleting a lock that a running browser holds corrupts the profile.

## Why this does not happen the same way here

[invisible_playwright_mcp](https://github.com/oss-invisible/playwright_mcp)'s server went the other way
entirely, and the history is worth the paragraph because it is the same trade
seen from both ends. Until 0.39.0 a session could hold up to eight browsers
under names you invented; until 0.41.0 every tool also carried a session
identifier, and one process juggled several sessions behind it. Both are gone:
**a server holds two browsers, `main` and `support`, and no more**, and
`browser_open` opens or reopens one of those two rather than adding to a pool.
Each has its own identity, and passing a new seed, proxy or profile to
`browser_open` replaces that browser with somebody else.

The collision above does not happen by default, because neither browser uses a
profile directory unless you give it one. What you give up is running more than two
identities at once through one registered server: for a third you register a
second server. Neither shape is better in the abstract - Microsoft's puts the
choice in a flag and ours puts it in how many servers you register.

Where the same class of problem does reach us is persistent profiles, because
the constraint is the browser's, not the server's - the same reason a
[logged-in session has to be handled deliberately](ai-agent-login-to-a-website.md). One directory, one live
browser. Ask `browser_open` for a directory that is already held and it refuses
before launching, naming who holds it, rather than hanging on the lock.

## Short answers to the questions that lead here

**Why does it say the browser is in use when nothing is running?** Because the
lock is on the profile directory and can survive the process that took it.

**Does `--isolated` lose my logins?** Yes. That is what isolated means. Use
`--storage-state` if you need a specific logged-in state without a shared
profile.

**Can I run two MCP browser clients at once?** Yes, with `--isolated` or with a
distinct `--user-data-dir` per client. Not on one shared persistent profile.

**Is this a bug?** Partly. The profile lock is a browser constraint and correct.
The upstream reports of the state surviving a close or a failed install are closed
as completed.

**See also:** [Playwright MCP best practices](playwright-mcp-best-practices.md)
for the settings worth choosing on purpose,
[Playwright MCP vs the CLI](playwright-mcp-vs-cli.md), and
[the MCP server](mcp-server.md) for this project's session model.

## Sources

- [microsoft/playwright-mcp](https://github.com/microsoft/playwright-mcp), retrieved 2026-12-26, for `--isolated`, `--user-data-dir`, `--storage-state`, the per-workspace profile directory and the documented one-instance-per-profile constraint.
- The error text, in [microsoft/playwright](https://github.com/microsoft/playwright/blob/main/packages/playwright-core/src/tools/mcp/browserFactory.ts), retrieved 2026-12-26.
- Upstream issues describing the failure modes above, all closed as completed when checked on 2026-12-26: [#942](https://github.com/microsoft/playwright-mcp/issues/942) (fails on first attempt), [#891](https://github.com/microsoft/playwright-mcp/issues/891) (lock on the fixed profile), [#1245](https://github.com/microsoft/playwright-mcp/issues/1245) (state not released after close), [#1294](https://github.com/microsoft/playwright-mcp/issues/1294) and [#1305](https://github.com/microsoft/playwright-mcp/issues/1305).

---

*Written while maintaining a competing MCP browser server. The section about our
own design says what it costs, and the last paragraph of it says where we have
the same problem.*
