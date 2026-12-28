---
title: "What is an MCP client?"
description: "An MCP client is the part of an AI application that holds the connection to one MCP server. What it does, the messages it sends, and how it differs from a host."
parent: "Using the Agent"
nav_order: 97
---

# What is an MCP client?

An MCP client is the part of an AI application that holds the connection to one
MCP server: it starts or reaches the server, asks what the server offers, and
sends the calls the model decides to make. In everyday speech people also call
the whole application, such as Claude Desktop or an editor, an MCP client. The
specification keeps the two apart, and the difference explains a few things
that otherwise look odd.

## Host and client

The **host** is the program you use. The **client** is a component inside it,
and the host creates one client for every server you add. Three servers in your
configuration means three clients, each with its own connection and none aware
of the others.

This is why one server can fail while the rest keep working, and why a server
sees only what its own client sends it. Deciding which tools the model is shown,
asking you to approve a call and keeping a log are jobs of the host.

## What a client does

On a stdio server, which runs as a program on your machine, the client:

- starts the process with the command and arguments you configured;
- agrees a protocol version with it;
- asks for the lists of tools, resources and prompts it wants to use;
- sends `tools/call`, `resources/read` or `prompts/get` when needed;
- reads the results, errors included, and hands them to the host;
- closes the process when the session ends.

On a remote server the first step becomes an HTTP connection to a URL, usually
with authentication, and there is no process to close.

## The first messages on the wire

On stdio each message is one line of JSON-RPC 2.0. A client speaking revision
2025-11-25 opens like this, before it does anything else:

```json
{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2025-11-25","capabilities":{},"clientInfo":{"name":"example-client","version":"1.0.0"}}}
```

The server answers with the version it will speak, its capabilities, its name
and version, and often a block of instructions for the model. The client then
says it is ready, and asks for the tools:

```json
{"jsonrpc":"2.0","method":"notifications/initialized"}
{"jsonrpc":"2.0","id":2,"method":"tools/list"}
{"jsonrpc":"2.0","id":3,"method":"tools/call","params":{"name":"browser_list","arguments":{}}}
```

The second line has no `id`, because it is a notification and nothing comes
back. The last asks `invisible-playwright-mcp`, a server that drives a Firefox
browser, which browsers it has open.

Revision 2026-07-28 removed this handshake. A newer client sends every request
with its version and capabilities attached, and may first call
`server/discover` to learn what the server supports.

## Old and new, together

Because of that change, the two ends have to speak a common form. The
specification calls the handshake revisions legacy, the newer ones modern, and
software that does both dual-era.

| Client | Server | Result |
| --- | --- | --- |
| legacy | legacy or dual-era | works |
| legacy | modern only | fails |
| modern only | legacy only | fails |
| dual-era | legacy | works, by falling back to `initialize` |
| modern or dual-era | modern or dual-era | works |

If a client that was recently updated cannot talk to a server that was not, this
table is the first place to look.

## Features a client can offer back

The relationship is not quite one way. A client can offer **elicitation**, which
lets a server ask you for something in the middle of a task, such as a
confirmation or a missing value. A client that does not declare it is not asked.

Two older client features, **roots** and **sampling**, are deprecated as of
revision 2026-07-28. New servers take directories as ordinary arguments and call
a model provider directly.

## Adding a server to a client

Most clients read a small file or offer a command. The entry for a local server
holds the command to run:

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

The file's name and place differ from one client to the next, and a few use
another key or format. [The MCP server page](mcp-server.md) lists them, and
there are step by step pages for
[Claude Desktop](how-to-let-claude-desktop-control-a-browser.md),
[Cursor](how-to-add-a-browser-to-cursor-as-an-mcp-server.md) and
[VS Code](how-to-add-a-browser-to-vs-code-as-an-mcp-server.md). To check a
server with no AI application in the way, use
[MCP Inspector](mcp-inspector-test-a-server.md), which is itself a client. To
drive a server from your own code, see
[writing an MCP client in Python](writing-an-mcp-client-in-python.md).

The browser takes commands only with your personal key, and a key turns
[tracking](https://github.com/oss-invisible/playwright/blob/main/docs/tracking.md) on. Get it once per machine, in a terminal:
`uvx invisible-playwright-mcp key`.

## Conclusion

A client is the plumbing between an application and one server. You rarely
write one. Knowing that it is separate from the host makes a configuration with
several servers, and a failure in one of them, much easier to reason about.

## Short answers to the questions that lead here

**Is Claude Desktop an MCP client or a host?** A host, which creates a client
for each server. Most people say client.

**Can one client talk to several servers?** No. The host runs one client per
server.

**Do I need a language model to have a client?** No. MCP Inspector and a short
script are both clients with no model.

**What is the difference between an MCP client and an MCP server?** The client
asks and the server offers. The client lives in the application; the server
wraps the thing you want the model to reach.

## Sources

Read on 2026-12-26:

- [Architecture overview](https://modelcontextprotocol.io/docs/2026-07-28/learn/architecture)
  and [Understanding MCP clients](https://modelcontextprotocol.io/docs/2026-07-28/learn/client-concepts),
  for host and client, elicitation and the deprecated features.
- [The 2025-11-25 lifecycle](https://modelcontextprotocol.io/specification/2025-11-25/basic/lifecycle),
  for the handshake messages.
- [Versioning, revision 2026-07-28](https://modelcontextprotocol.io/specification/2026-07-28/basic/versioning),
  for the compatibility table and `server/discover`.
- [The stdio transport](https://modelcontextprotocol.io/specification/2026-07-28/basic/transports/stdio),
  for the client starting the server and the one message per line.
- This project's own server, for the tool in the example.

**See also:** [what is an MCP server](what-is-an-mcp-server.md);
[writing an MCP client in Python](writing-an-mcp-client-in-python.md);
[local or remote MCP server](local-vs-remote-mcp-server.md); and
[MCP tools, resources and prompts](mcp-tools-resources-and-prompts.md).

---

*The word is used loosely everywhere, and the loose use is fine until something
breaks and you need to know which part.*
