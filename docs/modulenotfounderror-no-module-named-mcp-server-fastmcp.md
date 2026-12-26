---
title: "ModuleNotFoundError: No module named 'mcp.server.fastmcp'"
description: "mcp 2.0 renamed FastMCP to MCPServer, so the old import raises ModuleNotFoundError. Pin mcp below 2, or move to mcp.server.mcpserver."
parent: "Using the Agent"
nav_order: 102
---

# ModuleNotFoundError: No module named 'mcp.server.fastmcp'

The MCP Python SDK 2.0, released on 2026-07-28, renamed `FastMCP` to `MCPServer`
and moved it to `mcp.server.mcpserver`. Code that imports `mcp.server.fastmcp`
and got a 2.x install raises this error. Either pin `mcp<2` in your
dependencies, or port the import and the class name to the new ones.

```text
ModuleNotFoundError: No module named 'mcp.server.fastmcp'
```

## Which versions you have

The newest release is 2.4.1 and the newest 1.x is 1.30.0, as listed on
[PyPI](https://pypi.org/project/mcp/#history) today. Check what your environment
actually resolved, because a server started with `uvx` installs into an
environment of its own:

```bash
python -c "from importlib.metadata import version; print(version('mcp'))"
```

The [migration guide](https://github.com/modelcontextprotocol/python-sdk/blob/v2.4.1/docs/migration.md)
says importing `mcp.server.fastmcp`, or anything below it, raises
`ModuleNotFoundError`, and newer 2.x releases add a pointer to the guide in the
message.

## Fix one: stay on 1.x

If you want the server running now, put an upper bound where your dependencies
live:

```toml
[project]
dependencies = [
    "mcp>=1.19.0,<2",
]
```

That bound is the one in our own MCP server, with the reason written next to it:
the server constructs `FastMCP` directly
([`pyproject.toml`](https://github.com/oss-invisible/playwright_mcp/blob/main/pyproject.toml)).
The migration guide gives the same advice to anyone who has not migrated, and says
the 1.x line keeps receiving critical fixes and security patches.

For a one-off run, constrain the resolve at the command line instead:

```bash
uvx --with "mcp<2" your-mcp-server
```

## Fix two: move to MCPServer

The class changed its name and its home. The minimal port is two lines:

```python
# 1.x
from mcp.server.fastmcp import FastMCP

# 2.x
from mcp.server.mcpserver import MCPServer, Context

mcp = MCPServer("Demo")
```

Submodules moved with it, from `mcp.server.fastmcp.*` to
`mcp.server.mcpserver.*`, and `FastMCPError` became `MCPServerError`. Read the
rest of the guide before you call it done, because several behaviours changed that
an import check will not show you:

- The server's default name is now `mcp-server`, not `FastMCP`. Anything keyed on
  `serverInfo.name` breaks.
- Transport options such as `port` moved from the constructor to the `run` calls.
- Type fields are snake_case in Python (`isError` is now `is_error`), while the
  JSON on the wire is unchanged.
- An `McpError` (now `MCPError`) raised inside a tool is sent as a protocol
  error, not as a tool result with `isError`.

## A second thing with the same name

`fastmcp` is also a package of its own on PyPI, imported as
`from fastmcp import FastMCP`. It is not the class inside the official SDK. Moving
to it is a choice, not a fix for this error, and it has its own version history.
Look at which line your code imports before you follow a guide.

## Why it started on a day you changed nothing

A server installed without an upper bound resolves the newest `mcp` the next time
the environment is built. That is what happens with a fresh CI machine, a
new `uvx` cache or a colleague's first install. Your own lock file protects your
project, but a published package protects its users only through the bounds in its
metadata. If you publish an MCP server on PyPI, declare the upper bound until you
have tested the next major.

## Conclusion

The error is a rename, not a broken install. Pinning `mcp<2` is the five-second
fix; porting to `MCPServer` is the lasting one, and it is worth reading the whole
migration guide for, because the parts that fail quietly are not the import.

## Short answers to the questions that lead here

**Why does `from mcp.server.fastmcp import FastMCP` fail now?** Version 2.0 of the
SDK renamed the class to `MCPServer` and moved it to `mcp.server.mcpserver`.

**Is FastMCP gone?** The name is gone from the official SDK 2.x. The separate
`fastmcp` package on PyPI still exists.

**Will reinstalling fix it?** Only if the reinstall picks a 1.x version. A plain
reinstall takes the newest release again.

**Do MCP clients care which SDK the server uses?** The wire format is defined by
the specification, not by the SDK, so clients are not affected by the rename
itself.

## Sources

- [MCP Python SDK migration guide, v2.4.1](https://github.com/modelcontextprotocol/python-sdk/blob/v2.4.1/docs/migration.md), read 2026-12-26.
- [`mcp` on PyPI, release history](https://pypi.org/project/mcp/#history), read 2026-12-26.
- [`fastmcp` on PyPI](https://pypi.org/project/fastmcp/), read 2026-12-26.
- [playwright_mcp, `pyproject.toml`](https://github.com/oss-invisible/playwright_mcp/blob/main/pyproject.toml), the bound and its comment.

**See also:** [How to build an MCP server](how-to-build-an-mcp-server.md),
[MCP tools, resources and prompts](mcp-tools-resources-and-prompts.md),
[Writing an MCP client in Python](writing-an-mcp-client-in-python.md).

*Written while maintaining [invisible_playwright](https://github.com/oss-invisible/playwright),
a Firefox patched at the C++ level, driven through Playwright's API.
The `mcp<2` bound in our own server is there for exactly this rename.*
