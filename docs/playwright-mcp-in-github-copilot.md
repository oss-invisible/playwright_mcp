---
title: "A browser MCP server in GitHub Copilot: setup and limits"
description: "Give Copilot's agent a real browser through MCP. The config block, why isolated matters more in an editor, and what the tool list costs."
parent: "Using the Agent"
nav_order: 35
---

# A browser MCP server in GitHub Copilot

Copilot's agent mode can call MCP tools, which means it can drive a browser if
you give it one. The setup is short. What is worth reading is the part after
the setup, because an editor is a different environment from a chat client and
two of the defaults that are fine elsewhere are wrong here.

## The setup

In current VS Code, Copilot's own MCP servers live in `.mcp.json` at the root of
the workspace, or in `~/.copilot/mcp-config.json` if you want them in every
project. The top-level key is `mcpServers`, and each entry names a command, its
arguments and which of its tools to expose.

For Microsoft's server:

```json
{
  "mcpServers": {
    "playwright": {
      "type": "stdio",
      "command": "npx",
      "args": ["-y", "@playwright/mcp@latest", "--isolated"],
      "tools": ["*"]
    }
  }
}
```

Older guides still point to a different file. `.vscode/mcp.json` with a
`servers` key belongs to VS Code's Local harness, which is deprecated and due
to be removed in February 2027. Copilot does not read that file directly: the
editor can forward an eligible definition to a Copilot session (one that uses
`${input:...}` or `${command:...}` is not eligible), and a new setup belongs
under `mcpServers` in `.mcp.json` or `~/.copilot/mcp-config.json`.

For this project's server the block is in
[the MCP server](mcp-server.md), which also lists the settings and every tool
with what it returns.

Then, in the chat input, choose the **Copilot** harness and the **Agent** role.
**Ask** is meant for read-only questions; **Agent** is the one that uses tools
to get something done.

## Why `--isolated` matters more in an editor

The example above passes `--isolated` on purpose. In an editor you are very
likely to be the person who also has an MCP browser registered in a terminal
assistant, and two clients on one persistent profile produce
[browser is already in use](playwright-mcp-browser-already-in-use.md). An editor
is exactly where that collision shows up, because an editor is where people run
two assistants at once without noticing.

If you need to be logged in, prefer `--storage-state` over a shared persistent
profile, for the same reason.

## The tool budget

A browser server adds twenty-odd tool descriptions for the model to choose from,
and in an editor you probably already have several servers registered. There is
a hard ceiling too: VS Code documents the error **Cannot have more than 128
tools per request** for Local-harness requests, and its remedy is **Configure
Tools**. In the Copilot format, the `tools` list of a server entry limits which
of its tools are exposed.

The size of one browser server, measured on ours on 2026-11-24: **20 tools,
11,565 characters of description, 4,718 tokens per turn** once each tool's
argument schema is counted with it. Register two browser servers
in an editor that already has a file server and a search server and you are
spending a meaningful slice of the context window on tool descriptions before
your question arrives.

Two habits keep this from biting, and
[MCP servers for Claude Code](best-mcp-servers-for-claude-code.md) applies the
same budget to the other assistant most people have open:

**Enable capabilities you use, not all of them.** `--caps` is additive on
Microsoft's server. Vision, pdf and devtools off unless a page forces it.

**Do not register two browser servers.** Overlapping tool names double the
context and make the model's choice worse. Pick one.

## What changes about how you prompt

In an editor the model has your repository in context, which is powerful and
also the source of the main failure mode: it will happily read the code and
guess what the page must look like rather than opening it.

- **Say "open the page" explicitly** when you want it observed rather than
  inferred. "Check whether the login form submits" reads code. "Open
  localhost:3000, fill the login form and tell me what happens" uses the browser.
- **Give it a stopping condition.** Same as anywhere else, and worse here,
  because an editor session is long and nobody is watching token spend.
  [Playwright MCP best practices](playwright-mcp-best-practices.md) has the rest.
- **Point it at your dev server, not production.** Obvious and routinely
  ignored.

## When the browser is the wrong tool here

An editor already has the code. If the question is answerable from the source,
the browser is a slow way to answer it, and every browser step costs a round
trip. Reach for it when the question is about **what the running page does** -
a layout that breaks, a request that fires, a flow that only fails in a real
browser - and not when it is about what the code says.

And if what you want is a repeatable check rather than an answer today, write a
Playwright test instead and let the CLI run it.
[Playwright MCP vs the CLI](playwright-mcp-vs-cli.md) has the split.

## Short answers to the questions that lead here

**Does Copilot support MCP?** Yes. Use the **Agent** role; **Ask** is for
read-only questions.

**Where does the config go?** `.mcp.json` at the workspace root for one
project, `~/.copilot/mcp-config.json` for all of them.

**Why does Copilot not use the browser tools?** Check that the role is
**Agent**, that the server started, and that its tools are selected in
**Configure Tools**.

**Can I use this with a local dev server?** Yes, and it is the best use of it in
an editor.

**Does it work in Cursor, Cline, Windsurf?** Yes. They take an `mcpServers`
block in files of their own, and Windsurf is now called Devin Desktop.
[The MCP server](mcp-server.md) lists where each client keeps it, including the
one that is not JSON.

**See also:** [Playwright MCP best practices](playwright-mcp-best-practices.md),
[running invisible_playwright_mcp with Claude Code](how-to-use-a-playwright-mcp-server-with-claude-code.md), and
[using an agent to test your own site](ai-agent-to-test-website.md).

## Sources

- [microsoft/playwright-mcp](https://github.com/microsoft/playwright-mcp), retrieved 2026-12-26, for the package name, `--isolated`, `--storage-state` and `--caps`.
- VS Code documentation, retrieved 2026-12-26: [MCP servers](https://code.visualstudio.com/docs/agent-customization/mcp-servers), [MCP configuration](https://code.visualstudio.com/docs/agents/reference/mcp-configuration), [tools](https://code.visualstudio.com/docs/agents/run/tools) and [agent harnesses](https://code.visualstudio.com/docs/agents/run/agent-harnesses).

---

*Written while maintaining a competing MCP browser server. The example block
registers Microsoft's, because in an editor it is the one most readers already
have and the advice does not depend on which you chose.*
