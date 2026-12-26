---
title: "Attempted to exit cancel scope in a different task (MCP Python)"
description: "The MCP Python client holds anyio cancel scopes, so the task that opens stdio_client must close it. Give each connection one owner task."
parent: "Using the Agent"
nav_order: 100
---

# Attempted to exit cancel scope in a different task (MCP Python)

The MCP Python SDK builds `stdio_client` and `ClientSession` on anyio cancel
scopes, and a cancel scope has to be exited by the asyncio task that entered it.
This RuntimeError means a connection was opened in one task and closed in
another. The fix is one task that opens, holds and closes the connection.

```text
RuntimeError: Attempted to exit cancel scope in a different task than it was entered in
```

## Why the task matters

A cancel scope is anyio's handle for "cancel everything inside this block". It
records the task that entered it, and on exit it compares the two:
[anyio 4.16.0, `_backends/_asyncio.py`](https://github.com/agronholm/anyio/blob/4.16.0/src/anyio/_backends/_asyncio.py#L471-L475)
raises this exact sentence when `current_task()` is not the host task.

You do not need to use anyio yourself to hit it. In the MCP Python SDK 1.30.0,
`stdio_client` opens a task group for its reader and writer, and
`ClientSession.__aenter__` opens another one for its receive loop. Each task
group owns a cancel scope. So every connection carries two of them, and both
belong to whichever task ran the `async with`.

## The shape that causes it

The usual cause is a wrapper that splits the context manager into two methods:

```python
from mcp import ClientSession
from mcp.client.stdio import stdio_client


class Connection:
    async def open(self, params):
        self._stdio = stdio_client(params)
        read, write = await self._stdio.__aenter__()
        self._session = ClientSession(read, write)
        await self._session.__aenter__()
        await self._session.initialize()

    async def close(self):
        await self._session.__aexit__(None, None, None)
        await self._stdio.__aexit__(None, None, None)
```

This works for as long as `open` and `close` happen to run in the same task. A
web server breaks that: one request handler opens the connection and a later one
closes it, and each request is its own task.

Tests break it too. In pytest-asyncio 1.5.0, a fixture that yields is set up with
one `runner.run` call and torn down with a second one
([`plugin.py`](https://github.com/pytest-dev/pytest-asyncio/blob/v1.5.0/pytest_asyncio/plugin.py#L414-L431)),
and `asyncio.Runner.run` creates
[a new task each time](https://github.com/python/cpython/blob/v3.13.0/Lib/asyncio/runners.py#L100).
A yielding fixture that wraps `stdio_client` therefore leaves the scope from a
task that never entered it.

## The fix: one task owns the connection

Run the whole `async with` inside a task of its own, and ask that task to stop
instead of closing the context yourself:

```python
import asyncio

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client


class Connection:
    def __init__(self, params: StdioServerParameters):
        self.params = params
        self.session = None
        self._owner = None

    async def _hold(self):
        try:
            async with stdio_client(self.params) as (read, write):
                async with ClientSession(read, write) as session:
                    await session.initialize()
                    self.session = session
                    self._ready.set_result(None)
                    await self._stop.wait()
        except BaseException as exc:
            if not self._ready.done():
                self._ready.set_exception(exc)
            raise
        finally:
            self.session = None

    async def open(self):
        self._stop = asyncio.Event()
        self._ready = asyncio.get_running_loop().create_future()
        self._owner = asyncio.create_task(self._hold())
        try:
            await self._ready
        except BaseException:
            self._stop.set()
            await asyncio.gather(self._owner, return_exceptions=True)
            raise

    async def close(self):
        owner, self._owner = self._owner, None
        if owner is not None:
            self._stop.set()
            await owner
```

`open` and `close` can now be called from any task, because neither of them ever
touches a scope. The `_ready` future is what keeps errors honest: if the server
fails to start, `open` raises that error instead of returning a dead object.

## What happens when the error is swallowed

We met this in the web interface of our own MCP server. Deleting the default
conversation closed its link from a request task, and because the same task that
had opened it was also running the web server, the cancellation landed on the
server: the process exited with code 1
([commit f868bcd](https://github.com/oss-invisible/playwright_mcp/commit/f868bcd91a35317694978fd27696c71d98841233)).

The other closes were worse in a quieter way. Their scopes belonged to request
tasks that had already finished, so the same wrong exit raised the RuntimeError,
and an `except` around teardown discarded it. Every close was wrong, and only one
of them had something alive to damage. If you have a `try/except` around a close,
log what it catches before you trust it.

## When you need none of this

If the connection lives inside one function, keep the plain form:

```python
async with stdio_client(params) as (read, write):
    async with ClientSession(read, write) as session:
        await session.initialize()
        ...
```

The owner task is for the case where opening and closing are separate events in
your program: a server's lifespan, a pool, a UI with a disconnect button. In a
pytest suite, either open the connection inside each test, or give the fixture an
owner task as above and yield the `Connection`.

## How to test that it stays fixed

A fake transport cannot have this defect, because the defect is about which task
owns a real context manager. The test has to start a real stdio server, call
`open` in one task and `close` in another:

```python
async def test_close_from_another_task(params):
    link = Connection(params)
    await asyncio.create_task(link.open())
    await asyncio.create_task(link.close())
```

Run it against the two-method version above and it fails with the error at the top
of this page, which is how you know it is testing the right thing.

## Conclusion

A context manager that owns a cancel scope is not two functions you may call from
different places. Keep the `async with` inside one task and send that task a
signal. The same rule covers task groups and anything else built on them.

## Short answers to the questions that lead here

**What does "Attempted to exit cancel scope in a different task" mean?** An anyio
cancel scope was entered by one asyncio task and exited by another. With the MCP
SDK it almost always means `__aenter__` and `__aexit__` were called from
different tasks.

**Can I catch it and ignore it?** No. The exit did not do its job, so the reader
and writer tasks and the server process are not cleanly shut down.

**Why does it appear only in my tests?** A yielding async fixture is set up and
torn down in two different tasks, so an `async with` around the client is entered
in one and left in the other.

**Does `asyncio.wait_for` cause it?** It can: on Python 3.11, `wait_for` with a
timeout runs the coroutine you pass it in a new task, so wrapping `__aenter__`
alone moves the scope. Python 3.12 awaits it in the current task.

## Sources

- [anyio 4.16.0, asyncio backend, the check that raises](https://github.com/agronholm/anyio/blob/4.16.0/src/anyio/_backends/_asyncio.py#L471-L475), read 2026-12-26.
- [anyio documentation, cancellation and timeouts](https://anyio.readthedocs.io/en/stable/cancellation.html), read 2026-12-26.
- [MCP Python SDK 1.30.0, stdio client](https://github.com/modelcontextprotocol/python-sdk/blob/v1.30.0/src/mcp/client/stdio/__init__.py), read 2026-12-26.
- [CPython 3.13.0, `asyncio/runners.py`](https://github.com/python/cpython/blob/v3.13.0/Lib/asyncio/runners.py#L100), read 2026-12-26.
- [CPython 3.11.0](https://github.com/python/cpython/blob/v3.11.0/Lib/asyncio/tasks.py) and [3.12.0](https://github.com/python/cpython/blob/v3.12.0/Lib/asyncio/tasks.py), `wait_for`, read 2026-12-26.
- [playwright_mcp, `link.py`](https://github.com/oss-invisible/playwright_mcp/blob/main/src/invisible_playwright_mcp/link.py), the owner task as we ship it.

**See also:** [Writing an MCP client in Python](writing-an-mcp-client-in-python.md),
[How to build an MCP server](how-to-build-an-mcp-server.md),
[Local or remote MCP server](local-vs-remote-mcp-server.md).

*Written while maintaining [invisible_playwright](https://github.com/oss-invisible/playwright),
a Firefox patched at the C++ level, driven through Playwright's API.
We found this one when closing one conversation took the whole interface down
([commit f868bcd](https://github.com/oss-invisible/playwright_mcp/commit/f868bcd91a35317694978fd27696c71d98841233)).*
