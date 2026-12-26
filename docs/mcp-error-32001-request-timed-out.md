---
title: "MCP error -32001: Request timed out, and where the limit is"
description: "MCP error -32001 is the client giving up on a request, after 60 seconds by default in the TypeScript SDK. Raise the limit or answer sooner."
parent: "Using the Agent"
nav_order: 101
---

# MCP error -32001: Request timed out, and where the limit is

MCP error -32001 means the client stopped waiting for your server's answer. In
the TypeScript SDK the default limit is 60 seconds per request. Fix it in two
places: raise the client's timeout for calls that are slow by nature, and make the
server answer early when it is only waiting for something else.

```text
McpError: MCP error -32001: Request timed out
```

## Which side raised it

The client raised it, not your server. In the TypeScript SDK 1.32.3, `-32001` is
[`ErrorCode.RequestTimeout`](https://github.com/modelcontextprotocol/typescript-sdk/blob/1.32.3/src/types.ts#L240),
and the request code falls back to
[`DEFAULT_REQUEST_TIMEOUT_MSEC`, which is 60000](https://github.com/modelcontextprotocol/typescript-sdk/blob/1.32.3/src/shared/protocol.ts#L106),
when nobody set another value. Your server may still be working when this
appears, and may finish the job after nobody is listening.

The Python SDK words it differently. Its client in 1.30.0 raises `McpError` with
the text `Timed out while waiting for response to ClientRequest. Waited N
seconds.` and the code 408
([`shared/session.py`](https://github.com/modelcontextprotocol/python-sdk/blob/v1.30.0/src/mcp/shared/session.py)).
If you see that sentence, the client is a Python one, and its limit is the
`read_timeout_seconds` you gave it.

## Where to raise the limit

It depends on the client. In code of your own on the TypeScript SDK, the request
options take `timeout` in milliseconds:

```ts
await client.callTool(
  { name: "slow_job", arguments: {} },
  undefined,
  { timeout: 180_000, resetTimeoutOnProgress: true, maxTotalTimeout: 600_000 }
);
```

`resetTimeoutOnProgress` is `false` by default, and a progress token is only
attached when you also pass `onprogress`, so a reset needs both. In Claude Code,
[the documentation](https://code.claude.com/docs/en/mcp.md) describes
`MCP_TIMEOUT` for a server that needs more than 30 seconds to start, a per-server
`timeout` in the configuration entry, and `MCP_TOOL_TIMEOUT` for all tool calls:

```bash
MCP_TIMEOUT=60000 claude
```

The current specification says senders
[should set a timeout on every request](https://modelcontextprotocol.io/specification/2026-07-28/basic/patterns/cancellation),
let it be configured, and always keep a maximum even if progress resets the clock.
A client with no limit at all is not following it either.

## The fix on the server side: answer early

A higher limit does not help the person whose client you do not control. If a tool
waits for something that takes minutes, such as a download, a build or a queue,
return immediately with the state and ask to be called again.

We made that change after the first call of our own browser MCP server could sit
for minutes: the engine, a large download, used to be fetched inside the first
browser launch, and a client with a short tool timeout showed a
timeout error that never mentioned a download
([commit 9997480](https://github.com/oss-invisible/playwright_mcp/commit/99974804299703440842068e5c35e2d0727d880b)).
Now the server starts the download when it starts, and `browser_open` answers with
how far it is, for example:

```text
the engine is not on this machine yet and is downloading now: 43% of 330 MB.
Call browser_open again in a minute; nothing else needs doing.
```

A model reads that sentence and calls again. The same shape works for any slow
tool: start the job, return a handle and a percentage, give the model a second
tool to ask for the result.

## Progress notifications, and what they do not do

The FastMCP context in the Python SDK 1.30.0 has `report_progress`:

```python
from mcp.server.fastmcp import Context, FastMCP

mcp = FastMCP("jobs")


@mcp.tool()
async def slow_job(steps: int, ctx: Context) -> str:
    for step in range(steps):
        await do_step(step)
        await ctx.report_progress(step + 1, steps)
    return "done"
```

It sends nothing if the request came without a progress token: the method returns
early. So progress alone does not move any client's clock. It helps only with a
client that asks for progress and also resets its timer on it.

## When it is not a slow tool

Some failures look alike in a client log. A server that crashes shows up as a
closed connection (`-32000` in the TypeScript SDK) or a failed start, not as
`-32001`. Text printed on stdout is a trap of its own: the TypeScript client
reports a parse error for that line and carries on, and if the text shared a line
with a response, the response is lost and the request times out. A first
start through `uvx` or `npx` downloads packages before the server can answer, so
the timeout that applies is the startup one. And a tool that hangs forever, for
example on a lock or an unread pipe, will time out at any limit: raise it once to
ten minutes, and if it still fails, look for the hang.

## Conclusion

`-32001` is a clock in the client. Raise it where the work is slow by nature, but
prefer a server that never makes the client wait for something it could have
reported instead.

## Short answers to the questions that lead here

**What is the default timeout for an MCP request?** 60 seconds in the TypeScript
SDK. The Python SDK client sets none unless you give it a read timeout, and
individual clients set their own values.

**Does sending progress stop the timeout?** Only if the client passed a progress
handler and asked for the timeout to reset on progress; the maximum still applies.

**Why does my tool fail after exactly one minute?** It hit the default request
timeout of a TypeScript-based client. Raise that client's timeout, or return the
state of the job early.

**Is -32001 an error from the server?** No. It is produced by the side that was
waiting.

## Sources

- [TypeScript SDK 1.32.3, `types.ts`](https://github.com/modelcontextprotocol/typescript-sdk/blob/1.32.3/src/types.ts) and [`protocol.ts`](https://github.com/modelcontextprotocol/typescript-sdk/blob/1.32.3/src/shared/protocol.ts), read 2026-12-26.
- [Python SDK 1.30.0, `shared/session.py`](https://github.com/modelcontextprotocol/python-sdk/blob/v1.30.0/src/mcp/shared/session.py) and [`server/fastmcp/server.py`](https://github.com/modelcontextprotocol/python-sdk/blob/v1.30.0/src/mcp/server/fastmcp/server.py), read 2026-12-26.
- [MCP specification 2026-07-28, cancellation and timeouts](https://modelcontextprotocol.io/specification/2026-07-28/basic/patterns/cancellation), read 2026-12-26.
- [Claude Code, connect to MCP servers](https://code.claude.com/docs/en/mcp.md), read 2026-12-26.
- [playwright_mcp, `engine.py`](https://github.com/oss-invisible/playwright_mcp/blob/main/src/invisible_playwright_mcp/engine.py), the download that reports itself.

**See also:** [Attempted to exit cancel scope in a different task](attempted-to-exit-cancel-scope-in-a-different-task.md),
[The MCP server: config blocks, settings, tools](mcp-server.md),
[How long the agent waits before it gives up](how-long-before-the-agent-gives-up.md).

*Written while maintaining [invisible_playwright](https://github.com/oss-invisible/playwright),
a Firefox patched at the C++ level, driven through Playwright's API.
The answer-early change came from our own first-run timeouts
([commit 9997480](https://github.com/oss-invisible/playwright_mcp/commit/99974804299703440842068e5c35e2d0727d880b)).*
