---
title: "Vercel agent-browser alternatives, compared honestly"
description: "Vercel's agent-browser is a Rust CLI that gives AI agents a browser. How browser-use, Playwright MCP, Stagehand and invisible_playwright_mcp compare on checkable facts."
parent: "Alternatives and Comparisons"
nav_order: 23
---

# Vercel agent-browser alternatives, compared honestly

Vercel's agent-browser is a native Rust command-line tool that gives an AI
agent a browser to drive, published under Apache-2.0. The alternatives doing
the same job are browser-use, Microsoft's Playwright MCP server, Stagehand
and invisible_playwright_mcp, and they differ less in what they automate than in how the agent
talks to them and which browser ends up running.

One disclosure before the comparison: this wiki is maintained by the people
behind invisible_playwright_mcp, one of the tools below. Read our row with that in mind. The
picks at the end name two other tools before they name ours.

## What Vercel's agent-browser actually is

The repository describes it as a browser automation CLI for AI agents, and
the shape of the thing follows from that word: it is a compiled binary an
agent runs as a separate process, not a library it imports. A daemon
persists between commands so a session survives from one invocation to the
next, and `--json` makes the output parseable rather than pretty.

Two details matter when you compare it with the rest. First, an agent can
also reach it over the Model Context Protocol, because the binary can run
as an MCP server, so it is not CLI-only in practice. Second, its default is
Chrome for Testing, driven over the Chrome DevTools Protocol, with other
engines and cloud providers as options. Its documentation also lists Firefox
150 or newer over WebDriver BiDi, where some commands are not supported.

Its feature list leans toward what an agent needs rather than what a test
suite needs: semantic locators and element refs, accessibility audits,
network interception and multi-session handling. That is a different
emphasis from a testing framework, and it is the clearest signal of who the
tool is for.

## The alternatives, on facts you can check

Every cell below was read from the project's own repository or documentation
on 26 December 2026. Licenses and runtimes change, so re-check before you
standardise on one.

| Tool | License | Browser it drives | How an agent talks to it | Runtime |
|---|---|---|---|---|
| Vercel agent-browser | Apache-2.0 | Chrome for Testing by default, Firefox over BiDi, or a cloud provider | CLI with JSON output, a skill, or an MCP server | Rust binary |
| browser-use | MIT | Chromium family, over the DevTools Protocol; its cloud browser by default | Python library, CLI or MCP server; its model decides each action | Python 3.11+ |
| Playwright MCP | Apache-2.0 | Chrome, Edge, Firefox or WebKit | MCP server; any MCP client calls its tools | Node.js 20+ |
| Stagehand | MIT | Chromium, over the DevTools Protocol | SDK with act, observe and extract calls, or the `browse` CLI and skill | TypeScript, Python or Go |
| invisible_playwright_mcp (ours) | MIT | Firefox, patched at the source level rather than a stock automation build | MCP server, or a local two-pane UI | Python 3.11+ |

Three honest notes on that table. Playwright MCP reads the page's
accessibility snapshot instead of screenshots, which keeps each step cheap
when a page exposes good semantics and hurts when it does not. Stagehand is
the one built to mix plain-language steps with hand-written browser calls in
the same script; its method names follow Playwright's, but it does not run on
Playwright, so existing Playwright code has to be ported. And browser-use has
by some distance the largest
community in this list, which matters more than any feature comparison when
you hit a problem at midnight.

## Where they genuinely differ

**Process shape.** A CLI binary and an MCP server are both out-of-process,
so a crash in the browser layer does not take your agent with it. A library
is in-process, which is simpler to debug and easier to bring down.

**Who decides the next action.** browser-use puts a model in the loop by
design, and Stagehand's act, observe and extract call one. Playwright MCP and
agent-browser are mainly used the other way, exposing actions and letting
whatever assistant you already run do the deciding. invisible_playwright_mcp does both,
depending on which of its two entry points you use.

**Language.** This is the boring criterion that decides most real adoptions.
Node-only or Rust-only rules a tool out of a Python shop as effectively as
any missing feature.

## Which one would I pick

- **You already run an MCP-first assistant and want the plainest hookup:**
  Playwright MCP. It is Microsoft's own, it speaks three browser engines,
  and there is nothing extra to learn.
- **You want AI-directed steps inside your own code:** Stagehand, because
  `act()` sits in the same file as your ordinary `goto` and `click` calls.
- **You want the biggest community and a Python agent loop:** browser-use.
  [Its own tradeoffs are covered here](browser-use-alternatives.md).
- **You want a compiled binary with no runtime to install and a daemon that
  holds sessions:** agent-browser.
- **You care that the browser presents as an ordinary desktop browser, and
  you want one seed to give the same identity on every run:**
  invisible_playwright_mcp, ours, conflict noted.

## Short answers to the questions that lead here

**What is Vercel's agent-browser?** A native Rust CLI, Apache-2.0 licensed,
that gives AI agents browser automation: navigation, semantic locators,
screenshots, network interception and multi-session handling, with a daemon
that persists between commands.

**Is agent-browser open source?** Yes, under Apache-2.0 as published in the
vercel-labs repository.

**What is the difference between agent-browser and browser-use?**
agent-browser is a compiled binary your own agent calls, from the shell or
over MCP. browser-use is an agent first: you give it a task and its model
decides the actions, and it can also be used as a CLI or an MCP server.

**Does Playwright have its own MCP server?** Yes. Microsoft publishes it
under Apache-2.0, it needs Node.js 20 or newer, and it drives Chromium,
Firefox or WebKit while exposing accessibility snapshots rather than
screenshots. Its README points coding agents to
[the Playwright CLI and its skills](playwright-mcp-vs-cli.md) instead.

**Is Stagehand the same as Playwright?** No. Stagehand v4 drives Chromium
over the Chrome DevTools Protocol, and its migration guide says it has no
Playwright dependency. Its method names look familiar, and act, observe and
extract let a step be written in plain language instead of a selector. It
ships TypeScript, Python and Go SDKs.

**See also:** [browser-use alternatives](browser-use-alternatives.md) for the
most-adopted option above, [Stagehand vs browser-use](stagehand-vs-browser-use.md)
for a direct comparison of two rows, and
[choosing an AI browser agent](best-ai-browser-agent.md) for the decision
framework these picks come from.

## Sources

- Vercel agent-browser repository, https://github.com/vercel-labs/agent-browser -
  description, Apache-2.0 license, Rust runtime, CLI and MCP interfaces,
  daemon, engines and feature list. Read 26 December 2026.
- browser-use repository, https://github.com/browser-use/browser-use - MIT
  license, Python 3.11 or newer, its CLI, library and MCP server. Read 26
  December 2026.
- Playwright MCP repository, https://github.com/microsoft/playwright-mcp -
  Apache-2.0, Node.js 20 or newer, accessibility-snapshot approach, browser
  coverage. Read 26 December 2026.
- Stagehand repository, https://github.com/browserbase/stagehand, and its
  Playwright migration guide,
  https://docs.stagehand.dev/v4/migrations/playwright - MIT license,
  TypeScript, Python and Go SDKs, no Playwright dependency. Read 26 December
  2026.

---

*From the [invisible_playwright_mcp](https://github.com/oss-invisible/playwright_mcp) wiki. invisible_playwright_mcp is one row
in the table above, not the first, and the picks name two other tools before
they name ours.*
