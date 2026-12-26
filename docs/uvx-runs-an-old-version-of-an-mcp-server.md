---
title: "uvx runs an old version of an MCP server: how to update it"
description: "uvx takes the newest release only on the first run, then reuses its cache. Refresh it with @latest, or pin an exact version in the client."
parent: "Using the Agent"
nav_order: 106
---

# uvx runs an old version of an MCP server: how to update it

If uvx runs an old version of your MCP server, it is doing what it documents. It takes the latest release on the first run only, and afterwards reuses the cached environment. Run `uvx your-server@latest` once to refresh the cache, restart the client, and pin an exact version if you want no surprises.

## What uvx keeps between runs

`uvx` builds a virtual environment in the uv cache and reuses it to avoid resolving and installing on every start. The uv documentation says it plainly: after the first invocation, `uvx` uses the cached version unless a different version is requested, the cache is pruned, or the cache is refreshed. A new release on PyPI changes none of those three things.

So a server registered months ago, with a client configuration like this, can still be the build from the day you added it:

```json
{
  "mcpServers": {
    "stealth": {
      "command": "uvx",
      "args": ["invisible-playwright-mcp"]
    }
  }
}
```

## Check which version is answering

Every MCP server states a name and a version when a client connects. The Python client shows both:

```python
result = await session.initialize()
print(result.serverInfo.name, result.serverInfo.version)  # server_info in 2.x
```

A caution if you write servers with the 1.x SDK: when the server does not set a version, the SDK fills in the version of the `mcp` package, which tells you nothing about your release. We set ours explicitly, with `mcp._mcp_server.version = __version__`, in [`mcp/server.py`](https://github.com/oss-invisible/playwright_mcp/blob/main/src/invisible_playwright_mcp/mcp/server.py) (line 307).

## Refresh once, then restart the client

```
uvx invisible-playwright-mcp@latest --help
```

The `@latest` suffix asks for the newest release and refreshes the cache, so the plain command uses it from then on. `--help` makes the command print and exit instead of starting a server that waits on stdin.

A running client still holds the process it started earlier. Quit and reopen the client, or reconnect the server from its MCP panel, before you judge the result.

Two heavier tools exist. `uvx --refresh` revalidates the cached data for all dependencies, which matters when the fix you are waiting for is in a library. `uv cache clean` empties the whole cache, the environments `uvx` built included, so everything is downloaded again.

## Watch for an installed tool

If someone ran `uv tool install` for the same package, even once, `uvx` uses that installed version by default, and refreshing the cache is not the point. See what is installed:

```
uv tool list
```

If your server is in the list, upgrade it with `uv tool upgrade` followed by the package name (here `invisible-playwright-mcp`), or remove it with `uv tool uninstall` and the same name, so that `uvx` goes back to its cache.

`upgrade` stays inside the version constraints given at install time. If the tool was installed with an exact version, it stays at that version.

## Choose what the client configuration asks for

| `args` | What the client gets |
|---|---|
| `["invisible-playwright-mcp"]` | the newest release on the first run, then the cache |
| `["invisible-playwright-mcp@latest"]` | a check for a newer release at every start |
| `["invisible-playwright-mcp@79.77.0"]` | that release until you edit the file |

`@latest` in a configuration is convenient, with a price: every start needs the network, and the start after a release spends time downloading. Clients give a server a limited time to come up (30 seconds by default in Claude Code, set with `MCP_TIMEOUT`), so a slow link can turn an update into a server that fails to connect. The pinned form is the one to use on a machine that runs unattended.

## If you publish the server, raise the floor

A user's cache keeps the dependencies that were resolved with your release. Publishing a fixed library changes nothing for them, even when your package would accept it.

We hit this with a fix that lived two libraries down: the browser could not start under Claude Desktop on Windows. Releasing the fixed library was not enough, so we released our server with a [higher minimum version](https://github.com/oss-invisible/playwright_mcp/commit/f70bfecf14efa60797aed499afc9390331875ebd) of the package that pins it. A cached environment is rebuilt when a new release of the tool is requested, and the floor guarantees that the rebuild gets the fixed version. The story of that error is in [side-by-side configuration is incorrect](claude-desktop-mcp-side-by-side-configuration-is-incorrect.md).

## Conclusion

Cached is the default. Use `@latest` when you want to move, a version number when you want to stay, and check for an installed tool if neither seems to work. When you maintain a server, ship a dependency fix as a new release with a raised minimum.

## Short answers to the questions that lead here

**Does uvx update automatically?** No. It resolves the latest version on the first run and reuses that environment until the cache is pruned or refreshed, or you ask for another version.

**How do I force uvx to use the newest version?** Run the command once with `@latest` after the package name, then restart your MCP client.

**Why did `@latest` not stick in my client?** The client was still running the old process, or its configuration points at a pinned version or a different command.

**Should I pin the version?** Pin it where an unannounced change would cost you. Use `@latest` where you would rather have fixes and can tolerate a slower start.

## Sources

Read on 2026-12-26: the uv documentation on [tools](https://docs.astral.sh/uv/concepts/tools/) and the [cache](https://docs.astral.sh/uv/concepts/cache/); the Python SDK 1.30.0 sources; the [Claude Code MCP documentation](https://code.claude.com/docs/en/mcp); and this repository's `pyproject.toml` and commit f70bfec.

**See also:** [the MCP server](mcp-server.md), [MCP error -32001 request timed out](mcp-error-32001-request-timed-out.md), [using a Playwright MCP server with Claude Code](how-to-use-a-playwright-mcp-server-with-claude-code.md), [local or remote MCP server](local-vs-remote-mcp-server.md).

*Written while maintaining [invisible_playwright](https://github.com/oss-invisible/playwright), a Firefox patched at the C++ level, driven through Playwright's API.*
