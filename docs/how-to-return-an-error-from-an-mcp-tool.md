---
title: "How to return an error from an MCP tool in Python"
description: "Raise ToolError: a tool that returns an error string reports success. How isError works, and what the newer 2.x Python SDK changes."
parent: "Using the Agent"
nav_order: 104
---

# How to return an error from an MCP tool in Python

To return an error from an MCP tool, raise an exception instead of returning a sentence that describes the problem. The Python SDK turns the exception into a result marked `isError: true`, which tells the client and the model that the call failed. On SDK 2.x raise `ToolError`, or your message may never arrive.

## A returned string is a successful call

An MCP tool result carries content and a flag. Whatever your function returns becomes the content, and the flag stays false:

```python
@mcp.tool()
def lookup(user_id: str) -> str:
    if user_id not in USERS:
        return f"Error: no user {user_id}"  # isError is false
    return USERS[user_id]
```

A model reading the word `Error` may well notice. Everything else does not: the client logs a success, a progress view draws a green row, and a harness that counts failures counts none.

We shipped this mistake. Our `browser_open` tool had three failure paths that ended in `return` (an unknown browser name, a plan that could not be built, an engine that would not start), so a client was told the call had succeeded with the refusal as its result. [The fix](https://github.com/oss-invisible/playwright_mcp/commit/14fd0867172c8b76df8b465d0980927ee6e1c3c8) kept the sentences and changed `return` to `raise`. The test drives a real stdio pipe, because `isError` exists only in the result a client receives: calling the Python function directly never builds one.

## Raise ToolError and let the SDK build the result

With the 1.x SDK, the line that ships `FastMCP`:

```python
from mcp.server.fastmcp import FastMCP
from mcp.server.fastmcp.exceptions import ToolError

mcp = FastMCP("users")
USERS = {"u1": "Ada"}

@mcp.tool()
def lookup(user_id: str) -> str:
    if user_id not in USERS:
        raise ToolError(f"no user {user_id!r}; known ids: {', '.join(USERS)}")
    return USERS[user_id]
```

The client receives `isError: true` with the text `Error executing tool lookup: no user 'u9'; known ids: u1`. In 1.x any exception behaves this way, so a plain `ValueError` also reaches the model with its message.

In 2.x that changed. In 2.0.0 every exception still kept its text, but from 2.1.0 only a deliberate `ToolError` or `ResourceError` does. Anything else counts as a crash: the client gets `Error executing tool lookup` and nothing more, and the server logs the traceback. That protects you from leaking internals through an unexpected exception, and it also means a server that signals failure with `raise ValueError(...)` goes quiet after the upgrade. Import from the new module:

```python
from mcp.server.mcpserver import MCPServer
from mcp.server.mcpserver.exceptions import ToolError

mcp = MCPServer("users")
```

If the import itself fails, see [No module named mcp.server.fastmcp](modulenotfounderror-no-module-named-mcp-server-fastmcp.md).

## When the failure carries data, return the result yourself

An exception becomes a message and nothing else. If the caller should branch on a cause without parsing English, build the result:

```python
from mcp.types import CallToolResult, TextContent

return CallToolResult(
    content=[TextContent(type="text", text="the profile is locked")],
    structuredContent={"opened": False, "cause": "profile_locked"},
    isError=True,
)
```

In 2.x the fields are spelled `structured_content` and `is_error`. Our server does this for `browser_open`: a `cause` taken from a closed list (`profile_locked`, `no_display`, `download_failed` and a few more) travels beside the sentence ([`mcp/state.py`](https://github.com/oss-invisible/playwright_mcp/blob/main/src/invisible_playwright_mcp/mcp/state.py), line 162). Returning `CallToolResult` with a declared model needs `mcp` 1.19 or newer, which is why that is our minimum.

## Protocol errors are for the request, not the work

The specification of 2026-07-28 separates two mechanisms. A protocol error is a JSON-RPC `error` object, for an unknown tool, a malformed `CallToolRequest`, or a server fault. A tool execution error is a normal result with `isError: true`, for an API failure, a value out of range, or a business rule. The specification says clients should hand execution errors to the model so it can correct itself; protocol errors they only may.

That decides which to use. A date in the past is an execution error, because the model can send another date. A missing capability is a reason to reject the request. In 2.x, raising `MCPError` inside a tool produces the protocol kind, so keep it for that case. In 1.x the tool wrapper turned that error into an `isError` result like any other exception.

## Write the message for the model

The text is what the model reads before it tries again, so say what was wrong and what to do next. `invalid input` gives it nothing to change. `departure date must be after today; send it as YYYY-MM-DD` does. Name the valid choices when there are few, as in the example above.

Keep it short. Claude Code gives Claude the text of an `isError` result, and past about 11,000 characters it keeps only the first 5,000 and the last 5,000. Leave secrets and file paths out: whatever you raise in a tool ends up in a transcript.

## The client has to read the flag

A tool execution error does not raise on the client side. A protocol error or a broken connection does.

```python
result = await session.call_tool("lookup", {"user_id": "u9"})
if result.isError:  # result.is_error in 2.x
    ...
```

Our own live view got this wrong. It read the text and ignored the flag, so every failure was drawn as a success: a page that failed with `NS_ERROR_UNKNOWN_HOST` showed as completed, with the error printed after it. [`link.py`](https://github.com/oss-invisible/playwright_mcp/blob/main/src/invisible_playwright_mcp/link.py) now has one function that returns the text and the flag together (`answer_of`, line 213).

## Conclusion

Report failure with the flag, not with words. Raise `ToolError` for anything the model can fix, return a `CallToolResult` when the failure carries data, keep `MCPError` for requests you reject outright, and check `isError` in any client you write. On 2.x, audit every plain `raise` in your tools.

## Short answers to the questions that lead here

**How do I send an error back from an MCP server?** Raise an exception inside the tool. In FastMCP the result comes back with `isError: true` and your message as its text.

**Why does the client show my failed tool as successful?** The tool returned a string. Only a raised exception, or a `CallToolResult` with `isError` set, marks the call as failed.

**Why does my client get "Error executing tool" with no detail?** On SDK 2.1.0 or newer, a plain exception keeps its text on the server. Raise `ToolError`.

**Should an unknown tool be an `isError` result?** No. The specification lists it among protocol errors, returned as a JSON-RPC error.

## Sources

Read on 2026-12-26: the MCP specification 2026-07-28, [server/tools, Error Handling](https://modelcontextprotocol.io/specification/2026-07-28/server/tools); the Python SDK sources at [v1.30.0](https://github.com/modelcontextprotocol/python-sdk/tree/v1.30.0), [v2.0.0](https://github.com/modelcontextprotocol/python-sdk/tree/v2.0.0) and [v2.4.1](https://github.com/modelcontextprotocol/python-sdk/tree/v2.4.1) with its migration guide; the [Claude Code MCP documentation](https://code.claude.com/docs/en/mcp); and this repository's commit 14fd086, `link.py` and `mcp/state.py`.

**See also:** [MCP tool design](mcp-tool-design.md), [writing an MCP client in Python](writing-an-mcp-client-in-python.md), [how to build an MCP server](how-to-build-an-mcp-server.md), [what a run should log](what-a-run-should-log.md).

*Written while maintaining [invisible_playwright](https://github.com/oss-invisible/playwright), a Firefox patched at the C++ level, driven through Playwright's API.*
