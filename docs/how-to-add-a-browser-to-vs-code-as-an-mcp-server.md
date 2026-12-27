---
title: "How to add a browser to VS Code as an MCP server"
description: "VS Code's Copilot agent reads MCP servers from mcp-config.json or a workspace .mcp.json. How to add a real browser there, check it started, and keep secrets out."
parent: "Using the Agent"
nav_order: 87
---


# How to add a browser to VS Code as an MCP server

VS Code's Copilot agent reads MCP servers from `~/.copilot/mcp-config.json`, for
every workspace, or from `.mcp.json` at the root of one workspace, under a
top-level `mcpServers` key: add an entry that runs `uvx invisible-playwright-mcp`
and the agent has a real Firefox to drive. Older guides show `.vscode/mcp.json`
with a `servers` key: that is the format of VS Code's Local harness, which its
documentation marks as deprecated.

The platform boundary first: the browser engine ships for Windows (x86_64) and
Linux on x86_64. There is no build for macOS or for Linux arm64, so on those
machines the server can be registered and will have nothing to run.

## Before you start

Three things have to be in place. AI features are enabled in VS Code and a local
folder is open. In the Chat view, **Copilot** is selected in the Session Target
dropdown, because the files below are the Copilot configuration. And
[uv](https://docs.astral.sh/uv/) is installed where VS Code can find it. On
Linux:

```bash
curl -LsSf https://astral.sh/uv/install.sh | sh
source $HOME/.local/bin/env
```

On Windows, in PowerShell:

```powershell
powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"
$env:Path = "$env:USERPROFILE\.local\bin;$env:Path"
```

The second line puts `uv` on the `PATH` of the shell you are in. Restart VS
Code after installing, so that it sees the new `PATH` too.

The browser takes commands only with your personal key, and a key turns
[tracking](https://github.com/oss-invisible/playwright/blob/main/docs/tracking.md) on. Get it once per machine, in a terminal:
`uvx invisible-playwright-mcp key`.

## The configuration file

Pick the file by audience. The user file, `~/.copilot/mcp-config.json` (or
`$COPILOT_HOME/mcp-config.json` when that variable is set), applies to every
workspace, and the same file is read by Copilot CLI on that machine. The
workspace file, `.mcp.json` in the project root, travels with the repository.
Both take the same shape:

```json
{
  "mcpServers": {
    "stealth": {
      "type": "stdio",
      "command": "uvx",
      "args": ["invisible-playwright-mcp"],
      "tools": ["*"]
    }
  }
}
```

`tools` is where you choose how much the agent gets. `["*"]` offers all twenty
tools of the server. A list of names offers only those, which keeps the model's
context smaller and removes the tools that act on a page when the job is only
reading:

```json
"tools": ["browser_open", "browser_navigate", "browser_read_text",
          "browser_snapshot", "browser_close"]
```

`browser_open` has to stay in any list: it is the only tool that opens a
browser, and the tools that work on a page answer that the browser is not open
until it has run. Choosing tools is not an approval setting. VS Code's approval
policy still applies to each call.

## Adding it from the editor instead

The same entry can be written through the interface. With Copilot selected, run
**Chat: Open Customizations** from the Command Palette (`Ctrl+Shift+P`), open
**MCP Servers**, and select **Add Server (+)** in the User group. Choose
**Command (stdio)**, give the command `uvx invisible-playwright-mcp`, name the
server `stealth`, and select **Global**, then **Copilot Global**. That writes to
the user file above. `MCP: Add Server` in the Command Palette starts the same
kind of guided flow.

Two neighbouring routes write somewhere else. The commands that open the profile
`mcp.json` or `.vscode/mcp.json`, and the `code --add-mcp` command line, edit the
editor's own format and not the Copilot files.

## Proxy, identity and secrets

The server is configured through environment variables, which go under `env` on
the entry:

```json
{
  "mcpServers": {
    "stealth": {
      "type": "stdio",
      "command": "uvx",
      "args": ["invisible-playwright-mcp"],
      "env": {
        "STEALTHFOX_PROXY": "${STEALTHFOX_PROXY}",
        "STEALTHFOX_SEED": "4242"
      },
      "tools": ["*"]
    }
  }
}
```

A proxy URL usually carries a password, so do not write it into the file,
least of all into a `.mcp.json` that gets committed. VS Code expands
`${NAME}` in `command`, `args` and `env` from the environment it runs in: set
`STEALTHFOX_PROXY` as a user environment variable, restart VS Code, and keep
only the reference in the file. The value takes the form
`http://user:pass@host:8080` or `socks5://host:1080`. With a proxy set, the
browser derives its timezone, locale and exit address from it.

The other variables worth knowing are `STEALTHFOX_SEED`, an integer that gives
the same identity on every run, `STEALTHFOX_PROFILE_DIR`, a folder where
logins persist, and `STEALTHFOX_HEADLESS` set to `0`, which shows the window.
The full list is on the [MCP server page](mcp-server.md).

## Check that it started, then give it one small task

In **Chat: Open Customizations > MCP Servers**, select the server to see its
state and output, or run `MCP: List Servers` and pick it there. A workspace file
follows Workspace Trust: in restricted mode its servers do not start, and in a
trusted workspace they start without a separate prompt, also after the file has
changed. Read a repository's `.mcp.json` before you trust the repository,
because a `stdio` entry is a program that runs on your machine.

The first run downloads the engine, more than 300 MB. The server
starts that download by itself, and a `browser_open` that arrives early answers
with the progress and asks to be called again. To do it beforehand, run
`uvx invisible-playwright fetch` in a terminal.

Then ask for something you can check:

> Use the stealth server. Open https://books.toscrape.com/ and tell me the title
> and price of the first book on the page.

The site is a practice sandbox. Expand the tool calls in the conversation and
confirm that `browser_open`, `browser_navigate` and a read actually ran. A
plausible answer with no tool call behind it proves nothing about the setup.

## Remote windows, dev containers and old files

In a Remote-SSH, WSL or dev container window, the Copilot user file is the one in
the home directory of the machine where the agent runs. The file on your own
computer is not forwarded. Install uv on that side, and set the variables there.

`.vscode/mcp.json` with a `servers` key belongs to VS Code's Local harness,
which is deprecated and due to be removed in February 2027. Copilot does not
read that file directly: the editor can forward an eligible definition to a
Copilot session (one that uses `${input:...}` or `${command:...}` is not
eligible), and a new setup belongs under `mcpServers` in `.mcp.json` or
`~/.copilot/mcp-config.json`.

## When the built-in browser tools are enough

VS Code ships browser tools of its own, and its guide points to them for browser
tasks that do not need an MCP server. For looking at a page of your own dev
server they may well be all you need. The server is worth registering when the
job needs what it adds: a proxy per browser, an identity that stays the same from
one day to the next, a second browser with its own exit, captured network
traffic, and a patched Firefox engine instead of a stock automation build.

## Conclusion

The working setup is one entry under `mcpServers` in
`~/.copilot/mcp-config.json` or the workspace's `.mcp.json`, running
`uvx invisible-playwright-mcp`. Keep secrets as `${NAME}` references, limit
`tools` when the job only reads, and check the first task by looking at the tool
calls.

## Short answers to the questions that lead here

**How do I add an MCP server to VS Code?** Add it under `mcpServers` in
`~/.copilot/mcp-config.json` for all workspaces or `.mcp.json` in one workspace,
or use **Chat: Open Customizations > MCP Servers > Add Server**.

**Why does my `.vscode/mcp.json` not show up in Copilot sessions?** Copilot does
not read that file directly. It uses the older `servers` format, and only
eligible definitions are forwarded.

**Where do I put a proxy password?** In a user environment variable, referenced
from the file as `${STEALTHFOX_PROXY}`, never written into a shared file.

**Why did the first `browser_open` only report progress?** The engine was still
downloading. Ask again when it has finished, or run
`uvx invisible-playwright fetch` first.

**Does it work on a Mac?** No. There is no macOS build of the engine.

## Sources

All retrieved 2026-12-26.

- [VS Code: Add MCP servers](https://code.visualstudio.com/docs/agent-customization/mcp-servers),
  for the guided setup, the Session Target and the built-in browser tools.
- [VS Code: MCP configuration reference](https://code.visualstudio.com/docs/agents/reference/mcp-configuration),
  for file locations, fields, `${NAME}` references, and the deprecated format.
- [VS Code: Manage and troubleshoot MCP servers](https://code.visualstudio.com/docs/agents/run/manage-mcp-servers),
  for server output, trust and remote workspaces.
- [oss-invisible/playwright_mcp](https://github.com/oss-invisible/playwright_mcp) and
  [the MCP server page](mcp-server.md), for the command, the tools, the
  environment variables and the engine download.

**See also:** [the browser MCP server in GitHub Copilot](playwright-mcp-in-github-copilot.md),
[adding the browser to Cursor](how-to-add-a-browser-to-cursor-as-an-mcp-server.md),
[what a second browser costs](what-a-second-browser-costs.md), and
[secrets in an agent task](secrets-in-an-agent-task.md).
Also: [the same setup in Zed](how-to-add-a-browser-to-zed-as-an-mcp-server.md).

---

*From the [invisible_playwright_mcp](https://github.com/oss-invisible/playwright_mcp) wiki.*
