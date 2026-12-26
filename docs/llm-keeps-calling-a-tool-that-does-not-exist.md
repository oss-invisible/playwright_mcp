---
title: "LLM keeps calling a tool that does not exist: the fix"
description: "Models call tool names they remember from elsewhere. Answer the call in your agent loop with the real list and what to do instead."
parent: "Using the Agent"
nav_order: 107
---

# LLM keeps calling a tool that does not exist: the fix

When an LLM keeps calling a tool that does not exist, the name often comes from its training data rather than your prompt, so you cannot edit it away. Answer the call inside your agent loop with the real tool names and what to do instead, and state the missing fact in the instructions the model reads first.

```
Unknown tool: session_list
```

That is how a server built on the Python SDK, ours included, answers a call for a tool it does not have. The name in that message is a wrong one, shown so that you recognise the error: no current release offers it, so do not call it.

## The name is not in your prompt

We saw this with our own MCP server. In twelve runs of a task that needed both of its browsers, six began with a call asking for a list of sessions, a tool the server had not offered for many releases. The word "session" appeared nowhere in what the model read: not the system prompt, not the server instructions, not any of the tool descriptions.

Earlier public versions of the server did have tools to list, start and check sessions, and they are gone. The likely explanation is that the model learned them from that public repository and reaches for them out of habit. The same can happen with any well-known library, a popular server with similar tools, or an API that renamed an endpoint.

So searching your prompt for the word will not find the cause, and no rewording of a tool description removes a habit learned before the conversation started.

## What the SDK answers on its own

Ask the Python SDK for a tool it does not have and it replies with a result marked `isError: true` and the text `Unknown tool: <name>`, both in 1.30.0 and in 2.4.1. The specification lists an unknown tool among protocol errors, returned as a JSON-RPC error, so do not rely on which of the two you will receive from some other server.

Either way the model learns one thing: that name is wrong. It does not learn which names exist, or that the thing it was looking for is unnecessary, so it guesses again, and each guess is a round trip and a full model turn.

## Answer in the loop, before the server sees it

Your loop already has the list of tools. Check the name against it and reply yourself:

```python
known = [t.name for t in (await session.list_tools()).tools]

if call_name not in known:
    result_text = (
        f"There is no tool called {call_name} here. Nothing has to be listed "
        f"or started first. Use one of: {', '.join(known)}."
    )
else:
    result = await session.call_tool(call_name, arguments)
    result_text = "".join(c.text for c in result.content if c.type == "text")
```

Send `result_text` back as the answer to that call, under its own call id. Chat APIs expect a reply for every tool call the model made, and dropping one breaks the next request.

The part that matters is the second sentence. A generic "no such tool" leaves the model to guess what was meant; write what the old name used to do and why it is not needed. Ours says that the two browsers are already there, so nothing has to be listed, started or chosen ([`agent.py`](https://github.com/oss-invisible/playwright_mcp/blob/main/src/invisible_playwright_mcp/agent.py), `unknown_tool` at line 197). Show the failure to whoever is watching too: a hidden correction makes a confused model look like a slow one.

## Say it before the first call

The reply above fixes the second attempt. The first is better fixed by telling the model what it has, in the server's `instructions` or your system prompt:

```python
mcp = FastMCP("browser", instructions="Two browsers, main and support. ...")
```

The specification describes `instructions` as optional guidance a server gives for using it well, and clients decide whether to pass them on. Claude Code loads them at the start of a session and cuts them past 4,096 characters, so put the facts that stop a wrong first call at the top.

## Count it instead of assuming

Log the first tool call of every run. A wrong one is easy to miss, because the agent usually recovers and finishes the task, only later and more expensively.

After [adding the reply and the instructions](https://github.com/oss-invisible/playwright_mcp/commit/2ccbde782709bb4dbc1e2df2001472a982ba2584), we ran the task six more times. The call for the missing tool appeared in none of them, turns took five calls instead of seven or eight, and about 27 seconds instead of 45, because the model went straight to work. Six runs are a small sample, so take it as a direction and not a benchmark.

A stub tool registered under the old name would also answer the call. It costs one more description in every request, and it advertises a name you want the model to forget.

## Conclusion

You cannot change what a model remembers, only what happens when the memory meets your server. Check names in the loop, answer with the real list and the reason, state the key fact up front, and measure the first call over several runs.

## Short answers to the questions that lead here

**Why does the model call a tool that is not in the list?** It remembers the name from training, from your earlier versions or from similar software.

**Should the server or the client handle it?** The client loop, when you own it: it knows the list and can answer without a round trip. A server can only return an error and, ideally, a helpful sentence.

**Does a stronger system prompt stop it?** It can reduce the first wrong call. Keep the reply in the loop too, for the runs where it does not.

**What should the error text contain?** The wrong name, the real names, and what to do in place of the missing tool.

## Sources

Read on 2026-12-26: the MCP specification 2026-07-28, [server/tools](https://modelcontextprotocol.io/specification/2026-07-28/server/tools) and [server/discover](https://modelcontextprotocol.io/specification/2026-07-28/server/discover); the Python SDK sources at [v1.30.0](https://github.com/modelcontextprotocol/python-sdk/tree/v1.30.0) and [v2.4.1](https://github.com/modelcontextprotocol/python-sdk/tree/v2.4.1); the [Claude Code MCP documentation](https://code.claude.com/docs/en/mcp); and this repository's commit 2ccbde7 and `agent.py`.

**See also:** [MCP tool design](mcp-tool-design.md), [how many MCP tools is too many](how-many-mcp-tools-is-too-many.md), [how to return an error from an MCP tool](how-to-return-an-error-from-an-mcp-tool.md), [writing an MCP client in Python](writing-an-mcp-client-in-python.md).

*Written while maintaining [invisible_playwright](https://github.com/oss-invisible/playwright), a Firefox patched at the C++ level, driven through Playwright's API.*
