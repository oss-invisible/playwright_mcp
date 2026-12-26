---
title: "asyncio: two coroutines open the same resource twice"
description: "A cache checked before an await is empty for every other caller too. Lock around the creation and check the cache again inside the lock."
parent: "Using the Agent"
nav_order: 108
---

# asyncio: two coroutines open the same resource twice

Two coroutines create the same resource twice when the cache is checked before an `await` and written after it: every caller that arrives in between also finds nothing. Hold an `asyncio.Lock` around the creation, check the cache again inside the lock, and leave a fast path outside it.

## Check, await, write

The code looks safe in a single-threaded event loop, and it is not:

```python
class Sessions:
    def __init__(self):
        self._live = {}

    async def get(self, key):
        found = self._live.get(key)
        if found is not None:
            return found
        service = await self._open(key)  # everyone else arrives here
        self._live[key] = service
        return service
```

Only one coroutine runs at a time, but it gives up control at every `await`. While the first is waiting for `_open`, the second reads the same empty dictionary and starts its own.

We had exactly this in the program that runs conversations in front of our MCP server, where `_open` starts a child process and performs the handshake with it. With an opening that took 200 ms, six concurrent calls for one conversation opened six connections and returned six distinct objects. Opening a saved conversation in the web page fires four requests at once, so users produced that concurrency without trying.

## What it looks like from outside

The extra processes are the visible half. The other half is state: six objects for one conversation are six copies of its history and listeners, and a page given one of the losers watches something that never advances, because the events are emitted on a different object.

Shutdown suffered too. `close_all` walked the dictionary, which held only the last object written, so it could not close what it had never recorded: connections survived the shutdown, each still holding a process.

It did not reproduce by hand on an idle machine. The window is only as wide as the slow operation, which is why this kind of bug appears under load, on a cold start, or on a slower computer.

## Lock the creation and look again

```python
import asyncio

class Sessions:
    def __init__(self):
        self._live = {}
        self._making = asyncio.Lock()

    async def get(self, key):
        found = self._live.get(key)
        if found is not None:
            return found
        async with self._making:
            found = self._live.get(key)  # ask again, inside
            if found is None:
                found = await self._open(key)
                self._live[key] = found
            return found
```

The second lookup is the part people leave out. Without it the callers queue on the lock and then each creates one anyway, one after another. The first lookup is the fast path: an object that already exists is returned without touching the lock. The Python documentation describes `asyncio.Lock` as a mutex for tasks, not for threads.

We use one lock, not one per key. It serialises only the creation of two objects at the same instant, which is rare and already expensive, while a dictionary of locks is a second registry to keep in step with the first. Another design stores the task instead of the result, putting it in the dictionary before the first `await`. It lets different keys be created in parallel, but you must remove a failed task, or every later caller gets the same old exception, and you should `asyncio.shield` it so one cancelled caller does not cancel it for all. ([The fix](https://github.com/oss-invisible/playwright_mcp/commit/f02cd340a0f39b1a896b04a3cfc333f3e1e2cc24); the current code is [`sessions.py`](https://github.com/oss-invisible/playwright_mcp/blob/main/src/invisible_playwright_mcp/sessions.py), line 114.)

## The same hole in "pick a free id"

Another method had the same shape. `new()` chose an id from the clock in milliseconds, checked that nothing used it, then awaited the creation. Two calls in the same millisecond computed the same id, and both found it free, because an object being created is in neither the dictionary nor on disk. The second caller received the first caller's conversation, history included.

The cure is to choose and register the id without releasing the lock:

```python
async def new(self):
    async with self._making:
        return await self._make(self._free_id())
```

Here `_make` opens the object and writes it to the dictionary, and it expects the caller to hold the lock. The rule is that "in progress" is a state, and something has to represent it. A lock held from the check to the write does that.

Deletion needs the same care. A delete that runs while a creation is in flight can finish first, and then the creation registers an object whose files were just erased. Ours takes the same lock and removes the entry before closing the connection.

## Write the test that fails first

Put a real `await` in the fake opener to hold the window open. The sleep is not a timing assertion; it only guarantees that the other callers arrive while the first is waiting. The test below assumes pytest-asyncio with `asyncio_mode = "auto"`, as in our suite.

```python
async def test_many_requests_at_once_open_one_connection():
    opened = []

    async def open_link(key):
        opened.append(key)
        await asyncio.sleep(0.2)
        return object()

    sessions = Sessions()
    sessions._open = open_link
    found = await asyncio.gather(*[sessions.get("one") for _ in range(6)])

    assert len(opened) == 1
    assert len({id(s) for s in found}) == 1
```

Run it on the old code and confirm it fails with six. Add one for two `new()` calls, one for a creation that raises (the next try must not be poisoned), and one for shutdown closing everything it opened. Ours live in [`test_one_conversation_one_server.py`](https://github.com/oss-invisible/playwright_mcp/blob/main/tests/test_one_conversation_one_server.py).

## Conclusion

Any `await` between a check and the write that records its result is a race, even without threads. Guard the whole stretch with a lock, check again inside, treat delete and close as part of the same critical section, and test with a slow fake.

## Short answers to the questions that lead here

**Can asyncio have race conditions without threads?** Yes. Coroutines interleave at every `await`, so data read before one may be stale after it.

**Why is the lock not enough on its own?** Callers that waited must look again, otherwise each one creates the object after the previous one.

**Is `asyncio.Lock` thread-safe?** No. It coordinates tasks on one event loop; use `threading.Lock` across threads.

**Does the fix slow down the common path?** No. An existing object is returned before the lock is touched.

## Sources

Read on 2026-12-26: the Python documentation on [asyncio synchronization](https://docs.python.org/3/library/asyncio-sync.html) and [`asyncio.shield`](https://docs.python.org/3/library/asyncio-task.html#asyncio.shield); this repository's commit f02cd34, `sessions.py` and `tests/test_one_conversation_one_server.py`.

**See also:** [writing an MCP client in Python](writing-an-mcp-client-in-python.md), [two browsers in one session](two-browsers-in-one-session.md), [Attempted to exit cancel scope in a different task](attempted-to-exit-cancel-scope-in-a-different-task.md), [the MCP server](mcp-server.md).

*Written while maintaining [invisible_playwright](https://github.com/oss-invisible/playwright), a Firefox patched at the C++ level, driven through Playwright's API.*
