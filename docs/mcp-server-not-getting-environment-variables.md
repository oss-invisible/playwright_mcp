---
title: "MCP server not getting environment variables: what is passed"
description: "By default the MCP SDKs pass a stdio server only a short list of variables. Declare the others in the env block of the server's entry."
parent: "Using the Agent"
nav_order: 103
---

# MCP server not getting environment variables: what is passed

An MCP server started over stdio may not get your shell's variables. By default
the official SDKs give the child a short allow list, such as `PATH` and the
user's home folders, plus the client's `env` block. Some clients pass more. Put
every variable your server needs in that block, which works everywhere.

## The list the SDKs pass

Unless the client says otherwise, the SDK builds the environment from a fixed
list and drops everything else. In the Python SDK 1.30.0
([`client/stdio/__init__.py`](https://github.com/modelcontextprotocol/python-sdk/blob/v1.30.0/src/mcp/client/stdio/__init__.py)):

- On Windows: `APPDATA`, `HOMEDRIVE`, `HOMEPATH`, `LOCALAPPDATA`, `PATH`,
  `PATHEXT`, `PROCESSOR_ARCHITECTURE`, `SYSTEMDRIVE`, `SYSTEMROOT`, `TEMP`,
  `USERNAME`, `USERPROFILE`.
- Elsewhere: `HOME`, `LOGNAME`, `PATH`, `SHELL`, `TERM`, `USER`.

Values that begin with `()` are skipped, because a shell function could ride
along in one. The TypeScript SDK 1.32.3 has
[a similar list](https://github.com/modelcontextprotocol/typescript-sdk/blob/1.32.3/src/client/stdio.ts),
and the Python SDK 2.x adds a few Windows names such as `PROGRAMDATA` and
`WINDIR`. In every case your `API_KEY`, `HTTPS_PROXY` or `DISPLAY` is not on it.
A client can also pass more than the SDK default. Claude Code gives a stdio
server your shell environment, unless `CLAUDE_CODE_MCP_ALLOWLIST_ENV=1` limits
it to a safe baseline plus the configured `env`
([environment variables](https://code.claude.com/docs/en/env-vars.md)). Test
rather than assume.

## Where to declare them

In a configuration file, add an `env` object to the server's entry:

```json
{
  "mcpServers": {
    "browser": {
      "command": "uvx",
      "args": ["invisible-playwright-mcp"],
      "env": { "STEALTHFOX_PROXY": "socks5://user:password@host:port" }
    }
  }
}
```

The block is added on top of the default list, so you do not have to repeat
`PATH`. Claude Code can fill these from your shell instead of storing them in the
file, with `${VAR}` or `${VAR:-default}` in `.mcp.json`
([documentation](https://code.claude.com/docs/en/mcp.md)):

```json
{ "env": { "API_KEY": "${API_KEY}" } }
```

If `API_KEY` is unset and has no default, Claude Code warns in `claude mcp list`
and passes the unexpanded text through, which looks like a broken key rather than
a missing one.

## In your own Python client

`StdioServerParameters` takes `env` and merges it over the defaults:

```python
import os

from mcp import StdioServerParameters

params = StdioServerParameters(
    command="uvx",
    args=["your-mcp-server"],
    env={"API_KEY": os.environ["API_KEY"]},
)
```

Passing `dict(os.environ)` works too, but it hands the server every secret in your
shell. Name what it needs.

## How to see what arrived

Have the server log the variable names, never the values, to stderr. On stdio,
stdout carries the protocol and a stray print corrupts it.

```python
import os
import sys

print(sorted(os.environ), file=sys.stderr)
```

Where the stderr of a server ends up depends on the client: Claude Desktop writes
it to a log file, and some clients show it in a panel.

## The opposite problem: a variable you removed comes back

Stripping a secret from the child environment is not enough if the child reads a
`.env` file. We stripped the model key from the environment the interface hands
its browser server, and the server read `.env` from the folder it inherited and
took the key back
([commit 5b1e862](https://github.com/oss-invisible/playwright_mcp/commit/5b1e86298ff62270555db04e386c4f4a172b8be4)).
The process that launched the browser held it anyway. The startup output had been
saying so, one line per process, and nobody was reading it.

So check both ends: what the client passes, and what your own start-up code loads.
If a secret must not reach a subprocess, drop it in the subprocess itself after
it has read its files.

## Conclusion

A missing variable in an MCP server is often not a shell problem. The client
may never have passed it. Declare it in `env`, prefer `${VAR}` expansion over a literal
key in a shared file, and log names to stderr when you doubt.

## Short answers to the questions that lead here

**Why does my server work in the terminal but not in the client?** The terminal
passes your whole environment. A client that keeps the SDK default passes a
short list plus the configured `env`.

**Do I need to add PATH to the env block?** No. The block is merged over the
default list, which already has `PATH`.

**Can the server read my `.env` file?** Only if its own code loads one, often
from the working directory it was started in, which you may not control.

**Is it safe to pass the whole environment?** It works, and it gives the server
every credential in your shell. Passing only what it needs is safer.

## Sources

- [Python SDK 1.30.0, stdio client](https://github.com/modelcontextprotocol/python-sdk/blob/v1.30.0/src/mcp/client/stdio/__init__.py), read 2026-12-26.
- [TypeScript SDK 1.32.3, stdio client](https://github.com/modelcontextprotocol/typescript-sdk/blob/1.32.3/src/client/stdio.ts), read 2026-12-26.
- [Python SDK 2.4.1, stdio client](https://github.com/modelcontextprotocol/python-sdk/blob/v2.4.1/src/mcp/client/stdio.py), read 2026-12-26.
- [Claude Code, connect to MCP servers](https://code.claude.com/docs/en/mcp.md) and [environment variables](https://code.claude.com/docs/en/env-vars.md), read 2026-12-26.
- [playwright_mcp, `runner.py`](https://github.com/oss-invisible/playwright_mcp/blob/main/src/invisible_playwright_mcp/runner.py), the environment given to the child.

**See also:** [The MCP server: config blocks and settings](mcp-server.md),
[Secrets in an agent task](secrets-in-an-agent-task.md),
[Local or remote MCP server](local-vs-remote-mcp-server.md).

*Written while maintaining [invisible_playwright](https://github.com/oss-invisible/playwright),
a Firefox patched at the C++ level, driven through Playwright's API.
The `.env` case is one we shipped and then fixed
([commit 5b1e862](https://github.com/oss-invisible/playwright_mcp/commit/5b1e86298ff62270555db04e386c4f4a172b8be4)).*
