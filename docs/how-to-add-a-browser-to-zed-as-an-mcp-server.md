---
title: "How to add a browser to Zed as an MCP server"
description: "Add a browser MCP server to Zed: the context_servers entry in settings.json, project trust, tool approvals, and an agent profile that only holds the browser."
parent: "Using the Agent"
nav_order: 89
---


# How to add a browser to Zed as an MCP server

Add a `context_servers` entry to Zed's `settings.json` with the command `uvx`
and the argument `invisible-playwright-mcp`, wait for the green dot next to the
server's name, and Zed's agent can open a real Firefox, read pages, click and
type. Zed calls these servers context servers, and the key in the file is named
that way, which is the usual reason a snippet copied from another editor does
nothing here.

You need [uv](https://docs.astral.sh/uv/) installed. The browser engine ships for
Windows (x86_64) and Linux (x86_64), not for macOS or Linux arm64.

## Add the server from the settings screen

Open **Settings > AI > MCP Servers**, choose **Add Server** and then **Add Local
Server**, and fill in the name `stealth`, the command `uvx` and the argument
`invisible-playwright-mcp`. Zed writes the entry into your settings file for you.

To write it yourself, run `zed: open settings file` from the command palette.
The file is `%APPDATA%\Zed\settings.json` on Windows and
`~/.config/zed/settings.json` on Linux:

```json
{
  "context_servers": {
    "stealth": {
      "command": "uvx",
      "args": ["invisible-playwright-mcp"]
    }
  }
}
```

The key `context_servers` sits at the top level of the file, next to your theme
and editor settings. Adding `"enabled": false` to the entry turns the server off
without deleting it.

The browser takes commands only with your personal key, and a key turns
[tracking](https://github.com/oss-invisible/playwright/blob/main/docs/tracking.md) on. Get it once per machine, in a terminal:
`uvx invisible-playwright-mcp key`.

## Put the browser's settings in env

The server reads its configuration from environment variables, and `env` in the
entry is where they go:

```json
{
  "context_servers": {
    "stealth": {
      "command": "uvx",
      "args": ["invisible-playwright-mcp"],
      "env": {
        "STEALTHFOX_PROXY": "http://user:pass@proxy.example.com:8080",
        "STEALTHFOX_SEED": "4242",
        "STEALTHFOX_PROFILE_DIR": "/home/you/browser-profile",
        "STEALTHFOX_HEADLESS": "0"
      }
    }
  }
}
```

All four are optional. A proxy makes the browser take its timezone, locale and
exit address from that proxy. A seed gives the `main` browser the same identity
on every run, and a profile folder keeps logins between sessions.
`STEALTHFOX_HEADLESS` set to `0` shows the window, which helps while you are
finding out what the agent does.

A proxy password written here is plain text on disk. That is tolerable in your
own settings file and a bad idea in one that gets committed.

## Project settings and Restricted Mode

A project can carry its own servers in `.zed/settings.json`, using the same
`context_servers` key. Zed opens every folder in Restricted Mode at first, and in
that mode servers defined by the project do not start. Trust the worktree, from
the icon in the title bar, after reading what the file runs.

Servers in your user settings are not held back by this: they start whether the
project is trusted or not. For a browser that you want everywhere, the user file
is the simpler choice. If you do commit a project entry, leave the proxy and the
profile path out of it.

## Decide which calls need your approval

By default Zed asks before running any tool, MCP tools included
(`agent.tool_permissions.default` is `confirm`). Reading a page is harmless and
clicking a button may not be, so allow the tools that only look and keep asking
for the rest. The key for an MCP tool is `mcp:<server>:<tool_name>`:

```json
{
  "agent": {
    "tool_permissions": {
      "tools": {
        "mcp:stealth:browser_open": { "default": "allow" },
        "mcp:stealth:browser_navigate": { "default": "allow" },
        "mcp:stealth:browser_read_text": { "default": "allow" },
        "mcp:stealth:browser_snapshot": { "default": "allow" }
      }
    }
  }
}
```

`browser_click`, `browser_click_at`, `browser_press_key`, `browser_type`,
`browser_evaluate` and `browser_upload_files` are among those worth a prompt,
since they act on a site in your name. An address can act too, as a confirm or
unsubscribe link does, so leave `browser_navigate` out of the list if the agent
will read pages you do not trust.

## A profile that only has the browser

With the editor's own tools and the browser's both on offer, a model may reach
for the terminal or a built-in fetch when you wanted the browser. An agent
profile settles that:

```json
{
  "agent": {
    "profiles": {
      "browser": {
        "name": "Browser",
        "tools": {},
        "enable_all_context_servers": false,
        "context_servers": {
          "stealth": {
            "tools": {
              "browser_open": true,
              "browser_navigate": true,
              "browser_read_text": true,
              "browser_snapshot": true,
              "browser_click": true,
              "browser_type": true,
              "browser_close": true
            }
          }
        }
      }
    }
  }
}
```

Pick the profile in the Agent Panel. It offers seven browser tools and nothing
else, so the model spends fewer tokens on tool descriptions too. Without a
profile like this, naming the server in the prompt helps: "use the stealth
browser to open the page".

## The first run, and when the dot is not green

The first time, ask for something you can check, such as the title of the first
book on `https://books.toscrape.com/`, a practice site. The agent should call
`browser_open` first, because nothing else works before a browser is open. If the
engine is still downloading, more than 300 MB on first start,
`browser_open` answers with the progress and asks to be called again. To have it
ready beforehand, run `uvx invisible-playwright fetch` in a terminal.

If the indicator is not green, hover it for the message. Run
`uvx invisible-playwright-mcp` in a terminal to see whether it starts there: if
it does and Zed cannot find `uvx`, put the full path of `uvx` in `command`, or
restart Zed if it was open while you installed uv.

A tool call that takes longer than a minute is cut off by Zed's default. Give a
slow server more time with `"timeout": 180` in its entry, in seconds, up to 600.

Two more things depend on how you run the agent. External agents in Zed, the
ones connected over the Agent Client Protocol, receive the servers configured in
Zed, and may read their own configuration files too. Terminal threads run a
command line agent with its own configuration, so the Zed entry does not reach
them.

## Conclusion

In Zed the whole setup is one `context_servers` entry and a green dot. Keep
secrets in your user settings, allow the reading tools and keep the prompt for
the ones that act, and use a small profile when you want the agent to stay in the
browser.

## Short answers to the questions that lead here

**How do I add an MCP server to Zed?** Add it under `context_servers` in
`settings.json`, or use **Settings > AI > MCP Servers > Add Server**.

**Where is the Zed MCP config file?** It is the settings file itself:
`%APPDATA%\Zed\settings.json` on Windows, `~/.config/zed/settings.json` on
Linux, or `.zed/settings.json` inside a project.

**Why does my project's server not start?** The worktree is probably still in
Restricted Mode.

**Can I stop Zed asking before every browser action?** Yes, per tool, with
`agent.tool_permissions.tools` and keys like `mcp:stealth:browser_read_text`.

**Does it work on macOS?** The browser engine does not ship for macOS.

## Sources

All retrieved 2026-12-26.

- [Zed docs: Model Context Protocol](https://zed.dev/docs/ai/mcp), for the
  entry format, the settings screen, approvals and external agents.
- [Zed docs: all settings](https://zed.dev/docs/reference/all-settings), for
  `context_servers`, `"enabled"` and the timeout.
- [Zed docs: trusted worktrees](https://zed.dev/docs/worktree-trust), for
  Restricted Mode.
- [Zed's source](https://github.com/zed-industries/zed), for the location of the
  settings folder and how a profile enables tools.
- [oss-invisible/playwright_mcp](https://github.com/oss-invisible/playwright_mcp) and
  [the MCP server page](mcp-server.md), for the tools, the variables and the
  engine download.

**See also:** [VS Code](how-to-add-a-browser-to-vs-code-as-an-mcp-server.md),
[Cursor](how-to-add-a-browser-to-cursor-as-an-mcp-server.md),
[what a second browser costs](what-a-second-browser-costs.md), and
[secrets in an agent task](secrets-in-an-agent-task.md).

---

*From the [invisible_playwright_mcp](https://github.com/oss-invisible/playwright_mcp) wiki.*
