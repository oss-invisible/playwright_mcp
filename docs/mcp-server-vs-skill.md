---
title: "MCP server or agent skill: which should give an agent a browser?"
description: "An MCP server gives typed tools and a live session; a skill gives instructions and often a command line. What each costs in context, and when to pick which."
parent: "Alternatives and Comparisons"
nav_order: 40
---

# MCP server or agent skill: which should give an agent a browser?

Use an MCP server when your client has no terminal, or when you want one set of
typed tools and a browser that stays open between steps; use a skill with a
command-line tool when the agent already runs commands and context is scarce; and
the two are not exclusive, since one plugin can ship both.

## What each one is

An **MCP server** is a program that advertises tools. Each tool has a name, a
description and a schema for its arguments, and the client makes them available
to the model. The [Model Context Protocol](https://modelcontextprotocol.io/docs/learn/server-concepts)
defines how that exchange works, so one server serves any client that speaks it.

An **agent skill** is a folder with a `SKILL.md` file: a name, a description and
instructions, plus optional scripts and reference files. The
[open format](https://agentskills.io) was started by Anthropic and is used by
several agent products. A skill adds knowledge, not a new kind of connection:
when the job needs a browser, the instructions usually tell the agent to run a
command-line program.

That difference decides most of the rest. Skills need a place to run commands;
[Anthropic's documentation](https://platform.claude.com/docs/en/agents-and-tools/agent-skills/overview)
describes them as living in an environment with a filesystem and a shell. A chat
application without one can still call an MCP server.

Side by side, they look like this. The server is a few lines of client
configuration that say which program to start:

```json
{
  "mcpServers": {
    "invisible_playwright_mcp": {
      "command": "uvx",
      "args": ["invisible-playwright-mcp"]
    }
  }
}
```

A skill is a file that says how to do one job:

```markdown
---
name: check-order-status
description: Look up an order on a supplier portal and report its status. Use when the user asks where an order is.
---

1. Open the portal's order page with the browser tools.
2. If the page asks for a sign-in, stop and ask the user to sign in.
3. Search for the order number the user gave.
4. Report the status and the date shown next to it.
5. Click nothing that changes or cancels the order.
```

The first gives a client a browser. The second assumes there is one already, and
holds no connection details at all.

## What each costs in context

A skill loads in stages. Anthropic's figures: about 100 tokens per skill for the
name and description at startup, under 5,000 tokens for the instructions once the
skill is used, and nothing for bundled files until the agent reads them. A script
that runs sends only its output back.

A tool definition is heavier. Take our own server as a measured example:
[invisible_playwright_mcp](https://github.com/oss-invisible/playwright_mcp) has
20 tools. Measured on 2026-11-24, their descriptions, names and argument schemas
came to 4,718 tokens, which is what a client pays on every request when it sends
all of them.

Not every client does. [Claude Code loads MCP tool definitions on demand by
default](https://code.claude.com/docs/en/mcp): at the start of a session it sees
only tool names and server instructions, and fetches a schema when it needs one.
In such a client the gap between the two shrinks a lot. Find out which kind of
client you have before arguing about tokens.

Definitions are only part of the bill. The page you read back is usually the
larger part, and it arrives through either route.

## Browser tools that ship as skills

Several browser projects now pair a command line with a skill.

| Project | How the skill is installed | MCP server too |
|---|---|---|
| [playwright-cli](https://github.com/microsoft/playwright-cli) | `playwright-cli install --skills` | Microsoft's separate playwright-mcp |
| [agent-browser](https://github.com/vercel-labs/agent-browser) | `npx skills add vercel-labs/agent-browser` | `agent-browser mcp` |
| [Stagehand](https://github.com/browserbase/stagehand) | `npx skills add browserbase/stagehand --skill browse` | Browserbase's [hosted server](https://docs.browserbase.com/integrations/mcp/introduction) |
| [browser-use](https://github.com/browser-use/browser-use) | `browser-use skill install` | `browser-use --mcp` |

Microsoft states the trade plainly in the playwright-cli README: coding agents
"increasingly favor CLI-based workflows exposed as SKILLs over MCP because CLI
invocations are more token-efficient", while MCP "remains relevant for
specialized agentic loops that benefit from persistent state, rich
introspection, and iterative reasoning over page structure".

The browser-use server is worth a look for a different reason: its README says it
exposes a single tool that runs Python, which shows that an MCP server does not
have to mean a long list of tools.

## Where the browser lives between steps

Browsing is stateful. The page, the cookies and the open tabs have to survive from
one step to the next.

With an MCP server, the server process holds them: the model calls a tool, the
browser stays where it was, and the next call continues from there. With a skill
and a command line, each command starts and ends, so the tool needs something
that keeps the browser alive. playwright-cli, for example, keeps named sessions
and lets you select one with `-s=name`.

If your task is a long back and forth with one page, check how the command line
you pick handles this before anything else.

## Trust and permissions

Both routes run somebody else's code on your machine.

A skill is instructions and often scripts that the agent will follow with
whatever access it has. Anthropic's advice is to use skills only from trusted
sources and to audit every bundled file, the same care you would give an
installed program. An MCP server is a program too, and it runs with your
permissions.

The difference is in what your client asks you to approve. An MCP server offers
named tools, which a client can allow or refuse one by one. A command-line tool
is reached through the shell, so the rule you write is about commands.

## How to choose

- **Your client has no shell**: an MCP server.
- **A coding agent with a terminal, and a large codebase competing for context**:
  a command line with its skill.
- **A client that loads tools on demand**: either works; pick the one whose
  browser behaviour you prefer.
- **Many clients, one setup**: an MCP server, because the protocol is what they
  share.
- **A procedure to repeat** (how your team logs in, what to check on a page):
  write a skill, and let it call whatever browser tool you already have,
  including MCP tools.

The last line is the most useful one. A skill says how to do a job; a server or a
command line gives the means. Our own plugin ships the MCP server together with
one small skill that explains how to get the browser engine when it is missing.

## Conclusion

Ask two questions. Can the agent run commands? Is context scarce? Two answers of
yes point to a skill with a command line, once you have checked that the tool
keeps the browser alive between commands if your task needs that. Otherwise an
MCP server is the simpler choice. Skills also sit well on top of a server, as the
place for your own instructions.

## Short answers to the questions that lead here

**Do skills replace MCP?** No. A skill carries instructions and files; MCP
connects a client to a running program. They solve different problems.

**Do skills use fewer tokens than MCP?** At startup, usually yes, compared with a
client that loads every tool definition up front. A client that loads tools on
demand narrows the difference.

**Can a skill use an MCP server?** Yes. Its instructions can tell the agent to
call tools the client already has.

**Are skills only for Claude?** No. The format is an open standard that other
agent products support.

## Sources

All retrieved 2026-12-26.

- [Agent Skills](https://agentskills.io), for the format and its origin.
- [Anthropic, Agent Skills overview](https://platform.claude.com/docs/en/agents-and-tools/agent-skills/overview), for the loading levels, the token figures and the security advice.
- [Claude Code, MCP](https://code.claude.com/docs/en/mcp), for tool search being on by default.
- [Model Context Protocol, server concepts](https://modelcontextprotocol.io/docs/learn/server-concepts), for what a server exposes.
- [microsoft/playwright-cli](https://github.com/microsoft/playwright-cli), for the quoted comparison, sessions and skill install.
- [Browserbase MCP documentation](https://docs.browserbase.com/integrations/mcp/introduction), for the hosted server.
- [vercel-labs/agent-browser](https://github.com/vercel-labs/agent-browser), [browserbase/stagehand](https://github.com/browserbase/stagehand) and [browser-use/browser-use](https://github.com/browser-use/browser-use), for their install commands.

**See also:**
[Best MCP servers for Claude Code](best-mcp-servers-for-claude-code.md) for what
is worth adding,
[Best MCP server for browser automation](best-mcp-server-for-browser-automation.md)
for the browser ones,
[agent-browser alternatives](agent-browser-alternatives.md) for the command-line
side, and
[Model Context Protocol alternatives](model-context-protocol-alternatives.md) for
other ways to give a model tools.

---

*Written while maintaining [invisible_playwright_mcp](https://github.com/oss-invisible/playwright_mcp),
an MCP server, which gives this page a side; the cases where a skill and a
command line fit better are listed above for that reason.*
