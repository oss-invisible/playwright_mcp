---
title: "What is an MCP server?"
description: "An MCP server is a program that gives an AI application tools, data and prompt templates. How it works, where it runs, and what to check before adding one."
parent: "Using the Agent"
nav_order: 96
---

# What is an MCP server?

An MCP server is a program that offers tools, data and prompt templates to an AI
application through the Model Context Protocol, so that a model can act on
things it could not reach by itself. A model can only produce text. With a
server attached, that text can become a file read, a database query or a click
in a browser, carried out by the server and reported back to the model.

## Host, client and server

The protocol names three parties, and mixing them up causes most of the
confusion.

- The **host** is the application you use: Claude Code, Claude Desktop, an
  editor with an agent in it.
- A **client** is a part of the host that holds one connection to one server.
- A **server** is the program on the other end of that connection.

A host with three servers configured runs three clients. The servers do not
talk to each other, and each one only knows what is sent to it. The model never
connects to anything: the host reads the server's list of tools, shows it to
the model, and sends a call when the model asks for one.

## What a server offers

There are three kinds of thing, and they differ by who decides when they are
used.

| Feature | What it is | Who controls it |
| --- | --- | --- |
| Tools | functions the server runs, which may change things | the model |
| Resources | read-only data, such as a file or a database schema | the application |
| Prompts | reusable message templates with arguments | the user |

A server does not have to offer all three. Many offer tools alone. The choice
between them is covered in
[MCP tools, resources and prompts](mcp-tools-resources-and-prompts.md).

## How a call travels

Messages are JSON-RPC 2.0. The client asks which tools exist with `tools/list`,
and each tool arrives with a name, a description and a JSON Schema for its
arguments. When the model wants one, the client sends `tools/call`. For a
server that drives a browser, that request looks like this:

```json
{
  "jsonrpc": "2.0",
  "id": 3,
  "method": "tools/call",
  "params": {
    "name": "browser_navigate",
    "arguments": { "url": "https://example.com" }
  }
}
```

The answer is a result holding content, usually text and sometimes an image,
with a flag, `isError`, for a call that failed. The model reads the failure like
any other result and can try something else.

The description and the schema are all the model gets to go on. A server with
vague descriptions is a server the model uses badly, however good its code is.

## Where a server runs

Two transports are standard. With **stdio**, the client starts the server as a
subprocess on your machine and talks to it over standard input and output. With
**Streamable HTTP**, the server is a web service that many clients reach over
the network, usually with authentication. The messages mean the same on both,
so the choice is about who the server must serve and where the data is:
[local or remote MCP server](local-vs-remote-mcp-server.md).

The protocol itself has changed. The revision of 2026-07-28 drops the opening
`initialize` handshake and protocol-level sessions, so that every request can
be handled on its own. A server built on an older SDK still speaks the older
form, this project's included, and a client that speaks both falls back to it.

## A real one to try

`invisible-playwright-mcp` is an MCP server that gives a model a Firefox
browser. Adding it to a client that takes a config file looks like this:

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

It offers twenty tools and no resources or prompts. Ask your assistant what is
on a page and these are the calls to expect: `browser_open` starts the
browser, `browser_navigate` loads the address, and `browser_snapshot` returns
what is on the page, with the elements the model can act on. The first start
downloads the browser, and `browser_open` says how far along it is until it is
there. Settings and every tool are on [the MCP server page](mcp-server.md).

The browser takes commands only with your personal key, and a key turns
[tracking](https://github.com/oss-invisible/playwright/blob/main/docs/tracking.md) on. Get it once per machine, in a terminal:
`uvx invisible-playwright-mcp key`.

To see the same calls without a model, point
[MCP Inspector](mcp-inspector-test-a-server.md) at it.

## Before you add a server

A local server is a program running as you, with your files and your network.
Installing one is installing software, so look at who publishes it and what it
needs.

Three further points matter once a model is driving it.

A tool's annotations, such as the hint that it only reads, are claims made by
the server. The specification says a client must treat them as untrusted unless
the server is trusted.

A person should be able to refuse a call. The specification asks for that, and
good hosts let you approve calls one at a time or pre-approve the safe ones.
Keep approval on for anything that writes, sends or buys.

What a tool returns can carry instructions. A browser reads whatever a page
says, including text written to steer the model, which is the subject of
[hidden text on web pages](what-hidden-text-does-a-browser-agent-read.md).
Limits that matter belong in the server's code, or in the host's permissions,
and not in a sentence asking the model to behave.

## Conclusion

An MCP server is a small program with a list of things it can do and a standard
way to ask for them. The value is that one server works with any client that
speaks the protocol. The care it deserves is the care you would give any
program you let act for you.

## Short answers to the questions that lead here

**Is an MCP server a web server?** It can be. A local one is usually a
subprocess with no network port at all.

**Does the model connect to the server?** No. The host does, and passes the
model the tool list and the results.

**Do I need to write one?** Only if nothing exposes what you need. If you do,
start with [how to build an MCP server](how-to-build-an-mcp-server.md).

**Is an MCP server the same as an API?** No. An API is what a program calls; an
MCP server describes its functions so that a model can choose among them, and
often calls an API to carry them out.

## Sources

Read on 2026-12-26:

- [Architecture overview](https://modelcontextprotocol.io/docs/2026-07-28/learn/architecture)
  and [Understanding MCP servers](https://modelcontextprotocol.io/docs/2026-07-28/learn/server-concepts),
  for the three parties, the three features and the transports.
- [The tools section of the specification](https://modelcontextprotocol.io/specification/2026-07-28/server/tools),
  for the call, the annotations and the advice on a human in the loop.
- [Versioning](https://modelcontextprotocol.io/specification/2026-07-28/basic/versioning)
  and [the changelog of that revision](https://modelcontextprotocol.io/specification/2026-07-28/changelog),
  for the removed handshake and the fallback.
- This project's own server, for the config block and the tools:
  `src/invisible_playwright_mcp/`.

**See also:** [MCP tools, resources and prompts](mcp-tools-resources-and-prompts.md);
[what is an MCP client](what-is-an-mcp-client.md);
[how to build an MCP server](how-to-build-an-mcp-server.md); and
[the MCP server](mcp-server.md) of this project.
Also: [MCP server or agent skill](mcp-server-vs-skill.md).

---

*A server is only as trustworthy as whoever wrote it, which is a sentence about
software and not about the protocol.*
