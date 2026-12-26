---
title: "MCP server failed to connect: what to check"
description: "An MCP server that fails to connect leaves its reason in the client's logs: where they are, how to run the server by hand, and what else to check."
parent: "Using the Agent"
nav_order: 91
---

# MCP server failed to connect: what to check

Start with your client's own record of the server, and if it does not say why, run the server's
command by hand in a terminal, where an error at startup prints straight to the screen. A failure to connect
is usually about a process, not about what the server does once it runs: the client could not start
it, or it ended before it answered. The examples below use this wiki's server, started as
`uvx invisible-playwright-mcp`, and the same steps apply to any server that talks over standard input
and output.

## First find out which failure you have

Three different things look alike in a chat window. Telling them apart saves you from changing the
wrong one.

| What you see | What it means | Where to look |
|---|---|---|
| the server is not listed at all | the client did not load your configuration | the config file, then a full restart |
| the server is listed as failed or disconnected | the process did not start, or exited | the client's logs and a manual run |
| the tools are listed, but a page will not open | the connection works and the browser does not | the text `browser_open` returns |

If you can see the tool list, stop debugging the connection. The third row is a different problem,
covered further down.

## Where the logs are

**Claude Code.** `claude mcp list` shows a status next to each server, such as `Connected` or
`Failed to connect`, and `claude mcp get <name>` shows one server in detail. Inside a session, `/mcp`
shows the same and lets you reconnect. A project server from `.mcp.json` that you have not approved
yet shows as pending approval, which is not a failure: run `claude` in the project folder and approve
it. If the server came with a plugin, `claude plugin list` shows the plugin, and its server appears in
`/mcp` too. For more detail, start a session with `claude --debug-file claude-debug.log` and search
that file.

**Claude Desktop.** The general `mcp.log` records connections and connection failures, and a file
named `mcp-server-<name>.log` holds what that server wrote to standard error. The folder is `%APPDATA%\Claude\logs` on Windows, `~/Library/Logs/Claude` on macOS and
`~/.config/Claude/logs` on Linux. In PowerShell, this prints them:

```powershell
type "$env:AppData\Claude\logs\mcp*.log"
```

**Other clients** have their own place, often an MCP panel, or a command such as `codex mcp list` or
`gemini extensions list`. A local server is meant to write diagnostics to standard error and never to
standard output, which carries the protocol, so a client that keeps standard error holds the server's
side of the story. This server writes no log file of its own.

## Run the server by hand

Run the exact command from your configuration in a terminal:

```bash
uvx invisible-playwright-mcp
```

A server that waits there with no error is doing its job: it is listening for a client on standard
input. Press Ctrl+C. A traceback or an error line instead is your answer. A command that is
not found means `uv` is not installed, or your terminal does not see it.

To go further, the MCP Inspector connects to the server and shows its tools, so it tells you whether
the server is healthy apart from your client:

```bash
npx @modelcontextprotocol/inspector uvx invisible-playwright-mcp
```

It needs a recent Node.js: its documentation lists the accepted versions. If the Inspector lists the
tools and your client does not, the problem is in the client or its configuration.

## The configuration mistakes that break the start

- **JSON that does not parse.** A missing comma or a trailing one is enough. Check the block in an
  editor that validates JSON.
- **The wrong key.** Many clients use `mcpServers`, Zed uses `context_servers` and Codex is
  configured in TOML. The [MCP server page](mcp-server.md) has the block for each, and its note
  that "added" is not "connected".
- **A command the client cannot find.** An application started from the desktop may not have the
  `PATH` your terminal has. Put the full path to `uvx` in `command`.
- **An environment the client did not pass on.** Many clients give a server started over standard
  input only a short list of environment variables. Anything it needs, such as a
  `STEALTHFOX_PROFILE_DIR`, goes in the `env` block of its configuration. Claude Code passes its own
  environment on, so for its plugin set the variable before you start it. The Gemini CLI extension
  does not inherit your shell's, so declare the server in `~/.gemini/settings.json` with an `env`
  block. [What is passed](mcp-server-not-getting-environment-variables.md) has the details.
- **A relative path.** The working directory of a server started by a client is not the folder you
  are in. Use absolute paths in arguments and settings.
- **A closed window that did not quit.** Claude Desktop has to be quit completely and reopened
  before it reads a changed configuration.

## A slow first start

The first `uvx` run downloads the package and its dependencies before the server process exists, so
the first launch can be the slow one. Running the command once in a terminal gets that done
ahead of time. If your client gives up first, Claude Code has a setting for it: a server that needs
more than 30 seconds to start gets more time with `MCP_TIMEOUT`, in milliseconds, for example
`MCP_TIMEOUT=60000 claude`.

The browser itself is not the cause of a timeout at this stage. It is a download of its own, more
than 300 MB, that the server starts in the background once it is running, and a `browser_open` asked
too early is answered with the progress. To get it out of the way, run
`uvx invisible-playwright fetch` beforehand.

## Connected, but the browser will not open

Here the server answered, so the connection is fine. `browser_open` returns a sentence and, in its
structured data, a `cause`:

| `cause` | What it means |
|---|---|
| `downloading` | the engine is being downloaded or verified; ask again shortly |
| `download_failed` | the download failed; `browser_open` again retries it |
| `profile_locked` | another Firefox holds the profile directory |
| `no_display` | a visible window was asked for and there is no display |
| `missing_libraries` | a system library the engine needs is not installed |
| `sandbox_blocked` | the operating system or a host sandbox refused to start the engine |
| `launch_failed` | the engine started and failed, or never answered; the sentence has its output |

Read the sentence before changing your configuration: it names the problem that your client's log
would only describe as a failed tool call. A page that loads and then refuses you is a third matter,
covered in [why agents get blocked](why-does-my-ai-agent-get-blocked.md).

## Conclusion

A failed connection is a process problem until shown otherwise: the client did not load the block,
could not find the command, or lost the server before it answered. The client's log and a manual run
show which of these it is, and the Inspector separates the server from the client. When the tools are
listed, the connection is done and the browser's own answer is what to read next.

## Short answers to the questions that lead here

**Why does my MCP server fail to connect?** The client could not start the command, the command
ended with an error, or the client never loaded the configuration.

**Where are Claude Desktop's MCP logs on Windows?** In `%APPDATA%\Claude\logs`.

**How do I check an MCP server in Claude Code?** With `claude mcp list`, `claude mcp get <name>` or
`/mcp` inside a session.

**The server connects but the browser does not open. Is that the connection?** No. Read what
`browser_open` answered.

## Sources

All read 2026-12-26.

- [Model Context Protocol, Debugging](https://modelcontextprotocol.io/docs/tools/debugging), for the
  Claude Desktop log folders, standard error, the environment and working directory notes.
- [Model Context Protocol, Connect local servers](https://modelcontextprotocol.io/docs/develop/connect-local-servers),
  for the names of the Claude Desktop log files.
- [MCP Inspector](https://modelcontextprotocol.io/docs/tools/inspector), for the command and the
  Node.js requirement.
- [Claude Code, Connect to tools via MCP](https://code.claude.com/docs/en/mcp), for `claude mcp
  list`, `claude mcp get`, `/mcp`, project approval and `MCP_TIMEOUT`.
- [uv, Using tools](https://docs.astral.sh/uv/guides/tools/), for how `uvx` runs a package.
- [oss-invisible/playwright_mcp](https://github.com/oss-invisible/playwright_mcp), server source, for
  the engine download and the launch causes.

**See also:** [letting Claude Desktop control a browser](how-to-let-claude-desktop-control-a-browser.md),
[the MCP server](mcp-server.md),
[using a Playwright MCP server with Claude Code](how-to-use-a-playwright-mcp-server-with-claude-code.md)
and [telling a browser problem from a model problem](browser-problem-or-model-problem.md).

---

*From the [invisible_playwright_mcp](https://github.com/oss-invisible/playwright_mcp) wiki. A
connection that fails is a process that did not answer, and the process usually says why.*
