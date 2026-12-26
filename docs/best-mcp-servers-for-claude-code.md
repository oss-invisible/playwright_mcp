---
title: "Which MCP servers are worth adding to Claude Code"
description: "Claude Code already does files, shell and git natively, so most starter lists recommend things it does not need. What is actually missing, and what each addition costs."
parent: "Alternatives and Comparisons"
nav_order: 34
---

# Which MCP servers are worth adding to Claude Code

The starter lists for this question have a problem: **most of what they
recommend, Claude Code already does.** It reads and writes files, runs shell
commands and drives git without any server at all. Adding a filesystem MCP
server to it duplicates a native capability and spends context doing it.

So the useful question is narrower: what can it *not* do, and is that gap worth
the context.

## What it already has

Files, shell, and anything reachable from a terminal. That last clause is
broader than it sounds - if a capability has a CLI, Claude Code can already use
it, and a server wrapping the same CLI adds a layer rather than a capability.

Before installing anything, the honest first question is whether the thing you
want has a command line. Very often it does, and you are done.

## What is genuinely missing

**A browser.** Claude Code has two ways to one without any server. Its
[Chrome integration](https://code.claude.com/docs/en/chrome), started with
`claude --chrome`, drives your own Chrome through the Claude in Chrome
extension, on a direct Anthropic plan. And a command line such as Microsoft's
[playwright-cli](https://github.com/microsoft/playwright-cli) drives a browser
from the shell; Microsoft's own MCP README says that route spends fewer tokens
for coding agents. A server earns its place when you want a browser those two
do not give you, or typed tools that any MCP client can use. Which one depends
on the job:
[choosing an MCP server for browser automation](best-mcp-server-for-browser-automation.md),
and if the job is debugging your own site rather than driving one,
[Playwright MCP vs Chrome DevTools MCP](playwright-mcp-vs-chrome-devtools-mcp.md).

**A structured view of a live system.** A database's schema and query results
arrive better through a typed tool than through parsing CLI output, and the
same goes for issue trackers with a real API.

**Something with no CLI at all.** Rarer than people assume, and the actual test
of whether a server is worth it.

## What each addition costs

Less than it used to. Claude Code's
[tool search](https://code.claude.com/docs/en/mcp) is on by default: at the
start of a session only tool names and server instructions are loaded, and a
tool's definition is fetched when the model goes looking for it.

It is not free, and not everywhere. Turn it off with
`ENABLE_TOOL_SEARCH=false`, or run a model older than Opus 4, Sonnet 4 or
Haiku 4.5, and every definition travels with every turn. Measured on our own
server's registry on 2026-11-24, with a tokenizer rather than a
characters-per-token rule of thumb: **20 tools, 4,718 tokens** (11,565
characters of description, plus the argument schemas that travel with them).
The cost that tool search does not remove is the choice: two servers with
overlapping verbs make the model pick wrongly.
[How many MCP tools is too many](how-many-mcp-tools-is-too-many.md) has the
arithmetic.

Claude Code sets no fixed cap on the number of tools per server. It does leave
out a tool whose full name, `mcp__<server>__<tool>`, is longer than 128
characters, so if a tool you know exists is being ignored, open `/mcp` and
look at its name before debugging the server.

## A defensible default

- **One browser route.** A server, the Chrome integration or a browser CLI, not
  two at once - the overlap is total.
- **Your database, read-only**, if the assistant is working against real data.
- **Nothing else until something specific fails**, because the failure tells you
  which server you actually needed.

This project's own server is the browser row, and its config block for Claude
Code is in [the MCP server](mcp-server.md). It is one entry in one category
rather than a recommendation for the set.

## Short answers to the questions that lead here

**What are the best MCP servers for Claude Code?** Whichever cover a capability
it does not already have. A browser beyond your own Chrome is the common real
one; filesystem servers usually duplicate what it already has.

**Do I need a filesystem MCP server with Claude Code?** No. It reads and writes
files natively.

**How many should I install?** As few as do the job. Each one adds verbs to
choose wrongly between, and some context even with tool search.

**Are there free MCP servers for Claude Code?** Most are open source. The model
tokens are billed by your plan either way, and a long agentic session is
turn-heavy.

**Why is my MCP server not showing up in Claude Code?** Usually the config file
or its scope. Run `claude mcp list`, or `/mcp` inside a session, to see what
Claude Code loaded and what failed to connect.

**See also:** [how to choose among MCP servers](best-mcp-servers.md),
[MCP on GitHub](mcp-servers-on-github.md) for judging one before installing it,
and [running invisible_playwright_mcp's browser from Claude Code](how-to-use-a-playwright-mcp-server-with-claude-code.md).

## Sources

- [Claude Code's MCP documentation](https://code.claude.com/docs/en/mcp), retrieved 2026-12-26, for tool search, the name limit and the commands.
- [Claude Code with Chrome](https://code.claude.com/docs/en/chrome), retrieved 2026-12-26, for the built-in browser integration and its plan requirement.
- [microsoft/playwright-mcp](https://github.com/microsoft/playwright-mcp), retrieved 2026-12-26, for the CLI-versus-MCP advice to coding agents.
- [The Model Context Protocol documentation](https://modelcontextprotocol.io/docs/learn/server-concepts), retrieved 2026-09-11, for `tools/list` and the shape of a tool declaration.
- This project's own MCP server registry, enumerated on 2026-11-24, for the 20 tools and the 4,718 tokens measured above.

---

*Written while maintaining one of the browser servers this page says you may
not need at all. The first section argues that most starter recommendations are
unnecessary, which includes anyone recommending ours for a job Claude Code
already does.*
