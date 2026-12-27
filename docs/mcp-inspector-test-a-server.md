---
title: "MCP Inspector: how to test an MCP server"
description: "Test an MCP server with MCP Inspector: the web client, the CLI, why each CLI call starts a new server, and what the exit codes mean."
parent: "Using the Agent"
nav_order: 95
---

# MCP Inspector: how to test an MCP server

MCP Inspector is the official developer tool for testing an MCP server: run
`npx @modelcontextprotocol/inspector` followed by the command that starts your
server, and it lists the tools, calls them and shows the raw protocol traffic.
It has a web client, a command line client and a terminal client. The examples
below run it against a real server, `invisible-playwright-mcp`, which drives a
patched Firefox.

## Three clients behind one command

The package is `@modelcontextprotocol/inspector` on npm. It needs Node.js
22.23.4+, 24.22.1+ or 26.12.1+ and runs through `npx` with no installation.

| Client | How to start it | Good for |
| --- | --- | --- |
| Web | `npx @modelcontextprotocol/inspector` | looking around, filling in forms, reading results |
| CLI | the same, with `--cli` | scripts and CI |
| Terminal | the same, with `--tui` | a machine with no desktop browser |

All three share one core, so the same server configuration behaves the same way
in each. The package also installs `mcpdo`, an experimental client that
connects once and keeps the connection open across several commands.

## Open the web client on a stdio server

Put your server's start command after the Inspector's name. For this project it
is what a client would register:

```bash
npx @modelcontextprotocol/inspector uvx invisible-playwright-mcp
```

The launcher prints a URL that carries a token for that run and opens it in
your browser. Use that exact URL: the small Node server behind the page can
start processes on your machine, and the token is what guards it. Set
`MCP_AUTO_OPEN_ENABLED=false` to stop it opening a tab.

The browser takes commands only with your personal key, and a key turns
[tracking](https://github.com/oss-invisible/playwright/blob/main/docs/tracking.md) on. Get it once per machine, in a terminal:
`uvx invisible-playwright-mcp key`.

In the Tools tab, pick a tool to see its description, its input schema drawn as
a form, and its annotations. Fill the form and call it. Images come back shown
as images, so `browser_take_screenshot` is visible in the page. The Protocol
panel shows each JSON-RPC request and response, which is where you look when a
client disagrees with you about what was sent.

One thing is specific to this server. On a machine that does not yet have the
patched browser, starting the server begins downloading it, and leaving the
server abandons a download that has not finished. Fetch it once first:

```bash
uvx invisible-playwright fetch
```

## Script it with the CLI

Each CLI run names one request with `--method`, prints the result and exits.
Start by asking the server who it is:

```bash
npx @modelcontextprotocol/inspector --cli uvx invisible-playwright-mcp \
  --method initialize
```

That prints the server's name and version, the protocol version, its
capabilities and its instructions, the text it gives a model about how to use
it. Then list the tools:

```bash
npx @modelcontextprotocol/inspector --cli uvx invisible-playwright-mcp \
  --method tools/list --format json | jq '.result.tools[].name'
```

This server answers with twenty tools, from `browser_open` to
`browser_evaluate`. It defines no resources and no prompts, so
`resources/list` and `prompts/list` come back empty. The `capabilities` block
still names both, because the Python SDK it is built on registers those
handlers for every server. Read the lists, not the capability flags.

`tools/list --strict` is worth a line in CI. It reports schema portability
problems, the sort that one model provider accepts and another rejects, and
exits `6` if any is severe.

## Why the second command fails

This is the trap that costs the most time with a stateful server. Run a
navigation from the CLI:

```bash
npx @modelcontextprotocol/inspector --cli uvx invisible-playwright-mcp \
  --method tools/call --tool-name browser_navigate \
  --tool-arg url=https://example.com
```

It fails, and correctly. The result has `isError: true` and reads
`Error executing tool browser_navigate: the main browser is not open. Call
browser_open to open it.` Calling `browser_open` first, in its own command,
does not help. That command starts a server, opens a browser and exits, and the
next command starts a new server with no browser at all. With a stdio server,
the connection is a process the Inspector starts, and the CLI holds it for one
request.

So test in one of two ways. In the web client a tab holds its connection, so
`browser_open`, then `browser_navigate`, then `browser_read_text` all reach the
same process. From a terminal, use `mcpdo`, which was built for exactly this.
Keep the single-shot CLI for requests that stand alone: `initialize`,
`tools/list`, and a tool such as `browser_list`, which answers even when
nothing is open.

The same reasoning applies to any server that keeps state between calls: a
database transaction, a logged-in session, an open file.

## Arguments, settings and files

Pass tool arguments one at a time with `--tool-arg key=value`. The Inspector
reads the tool's schema and converts numbers, booleans and objects for you. To
send the whole object at once, use `--tool-args-json`:

```bash
npx @modelcontextprotocol/inspector --cli uvx invisible-playwright-mcp \
  -e STEALTHFOX_HEADLESS=0 \
  --method tools/call --tool-name browser_open \
  --tool-args-json '{"seed": 7}'
```

`-e KEY=VALUE` sets an environment variable for a stdio server and can be
repeated. `STEALTHFOX_HEADLESS=0` shows the window, which helps when you want to
watch what a call did.

A tool that returns an image can be saved as a file with `--output shot.png
--output-format raw`. A screenshot also needs a browser opened on the same
connection, which is another job for the web client.

Secrets are worth a thought. A value written after `-e` sits in your shell
history, so keep a proxy password out of it.

## Read the exit code, not the text

The CLI maps each kind of failure to its own number, which lets a script branch
without reading prose.

| Code | Meaning |
| --- | --- |
| `0` | success |
| `1` | the command line was refused, or something unexpected broke |
| `3` | authentication failed or is required |
| `4` | the server could not be reached, timeouts included |
| `5` | the server said no: a tool returned `isError: true`, a tool or method does not exist, or a JSON-RPC error |
| `6` | `--strict` found a severe schema problem |
| `14` | a stdio server never started |

Code `14` is the one to know for a local server. It means the command could not
be run or exited before answering, and whatever the server printed to stderr
above the error is the diagnosis. Errors are also written as one line of JSON on
stderr, with a `code` and a `message`.

## Conclusion

Use the web client to explore a server and to follow a multi-step flow, and the
CLI for one request at a time and for CI. Against a server that keeps state,
remember that a new CLI command is a new server.

## Short answers to the questions that lead here

**How do I run MCP Inspector on my server?** `npx
@modelcontextprotocol/inspector` followed by the command that starts it.

**How do I test an MCP server from the command line?** Add `--cli`, name one
request with `--method`, and read the exit code.

**Why does my second CLI call say nothing is open?** Each run starts a new
server process. Use the web client or `mcpdo` for flows with more than one
step.

**Can it test a remote server?** Yes, with `--server-url` and `--transport http`.

## Sources

Read on 2026-12-26:

- [MCP Inspector](https://modelcontextprotocol.io/docs/tools/inspector) and its
  [CLI](https://modelcontextprotocol.io/docs/2026-07-28/tools/inspector/cli),
  [web client](https://modelcontextprotocol.io/docs/2026-07-28/tools/inspector/web)
  and [configuration](https://modelcontextprotocol.io/docs/2026-07-28/tools/inspector/configuration)
  pages: the clients, the Node versions, the methods, the options and the exit
  codes. The package version on npm that day was 2.21.0.
- [The server setup code of the MCP Python SDK 1.30.0](https://github.com/modelcontextprotocol/python-sdk/blob/v1.30.0/src/mcp/server/fastmcp/server.py),
  for the handlers it registers and for how a failing tool becomes `isError`.
- This project's own server: the twenty tools, the error sentence when no
  browser is open, and the download behaviour are read from
  `src/invisible_playwright_mcp/`.

**See also:** [the MCP server](mcp-server.md), for its settings and tools;
[local or remote MCP server](local-vs-remote-mcp-server.md);
[writing an MCP client in Python](writing-an-mcp-client-in-python.md), when you
want your own test instead of a tool; and
[when an MCP server fails to connect](mcp-server-failed-to-connect.md).

---

*Nothing here replaces reading the protocol panel: when a client and a server
disagree, the message on the wire is what was said.*
