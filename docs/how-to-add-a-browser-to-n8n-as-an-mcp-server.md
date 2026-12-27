---
title: "How to add a browser to n8n as an MCP server"
description: "Start the browser MCP server over HTTP and point n8n's MCP Client Tool node at it: endpoint, transport, timeout, and what the shared browsers mean for workflows."
parent: "Using the Agent"
nav_order: 88
---


# How to add a browser to n8n as an MCP server

Run `invisible-playwright-mcp` in HTTP mode on the machine that runs n8n, then
connect an **MCP Client Tool** node to your AI Agent with the endpoint
`http://127.0.0.1:8766/mcp` and the transport set to **HTTP Streamable**: the
agent then opens, reads and drives a real Firefox from inside the workflow.
n8n connects to MCP servers over the network, so unlike a desktop client it does
not start the server for you. You start it, and it keeps running.

This setup is for a self-hosted n8n on the same machine as the server. n8n Cloud
runs on n8n's infrastructure and cannot reach a loopback address on yours, and
the server has no authentication, so do not publish it on the internet to get
around that. The browser engine ships for Windows (x86_64) and Linux (x86_64),
not for macOS or Linux arm64.

## Start the server over HTTP

The browser needs your personal key, once per machine: `uvx invisible-playwright-mcp key`. Run it as the
user that runs the server, because the key is kept in that user's data folder. A key turns
[tracking](https://github.com/oss-invisible/playwright/blob/main/docs/tracking.md) on.

With [uv](https://docs.astral.sh/uv/) installed, one environment variable turns
the standard transport into an HTTP one:

```bash
STEALTHFOX_MCP_TRANSPORT=http uvx invisible-playwright-mcp        # Linux
```

```powershell
$env:STEALTHFOX_MCP_TRANSPORT = "http"; uvx invisible-playwright-mcp   # Windows
```

It listens on `127.0.0.1`, port `8766`, path `/mcp`. `STEALTHFOX_MCP_PORT`
changes the port. The settings of the browser belong to this process and not to
n8n, so set them here:

```bash
export STEALTHFOX_MCP_TRANSPORT=http
export STEALTHFOX_PROXY=http://user:pass@proxy.example.com:8080   # optional
export STEALTHFOX_SEED=4242                                       # same identity each run
export STEALTHFOX_PROFILE_DIR="$HOME/browser-profile"             # logins persist
uvx invisible-playwright-mcp
```

On first start the server begins downloading the engine, more than 300 MB, in
the background. A `browser_open` that arrives before it has
finished answers with the progress and asks to be called again.

## Connect the MCP Client Tool node

In the workflow, add an **MCP Client Tool** node to the **Tool** connector of
the AI Agent and fill in:

| Field | Value |
|---|---|
| Endpoint | `http://127.0.0.1:8766/mcp` |
| Server Transport | HTTP Streamable |
| Authentication | None |
| Tools to Include | Selected, or All |
| Options, Timeout | `180000` |

Three details save an hour. Include the `http://`: an endpoint typed without a
scheme is treated as `https://`, and this server does not speak TLS. Write
`127.0.0.1` rather than `localhost`, because the server listens on the IPv4
loopback address and `localhost` can resolve to the IPv6 one first. And check the
fields you see: the documentation page still names an **SSE Endpoint** field,
which belongs to the first version of the node and speaks the older SSE
transport that this server does not offer. If your node shows that, update n8n
and add the node again.

**Timeout** is in milliseconds and defaults to 60000. A minute is usually enough
for one call, and a slow page over a proxy is the case where it is not.

## Choose the tools

The server has twenty tools. Offering all of them to a workflow that only reads
pages costs tokens on every model call and gives the agent buttons it does not
need. Choose **Selected** and start with this set:

```text
browser_open
browser_navigate
browser_read_text
browser_snapshot
browser_click
browser_type
browser_close
```

Opening the list is also the connection test: n8n fills it by asking the server,
so seeing `browser_open` there means the endpoint, the transport and the server
are all right. Start with the tools that return text. Whether a screenshot
reaches your model as a picture depends on the model and the agent version, so
try it before a workflow relies on it.

## Tell the agent the order

The server has one rule an agent should know before it starts: nothing works
until a browser has been opened. Put it in the AI Agent's system message:

```text
You have a web browser through MCP tools.
1. Call browser_open before anything else.
2. Use browser_navigate, then browser_read_text or browser_snapshot.
3. If browser_open reports that the engine is downloading, wait and call it again.
4. Call browser_close when the task is finished.
Report only what you read on the page. If a page does not load, say so.
```

Then run the workflow once by hand with a task you can verify, such as reading
the title of the first book on `https://books.toscrape.com/`, a practice site,
and open the execution to see that the tools were called. An answer with no tool
call in it came from the model's memory.

## One server, two browsers, every workflow

The browsers belong to the server process, not to the workflow run. A browser
left open when an execution ends is still open for the next one, with its
cookies and its page, which is useful for a logged-in session and surprising if
you expected a clean start. It also means two workflows running at the same time
share the same two browsers, `main` and `support`.

For workflows started by a webhook or a schedule, limit n8n to one production
execution at a time:

```bash
export N8N_CONCURRENCY_PRODUCTION_LIMIT=1
```

That limit does not apply to manual runs or sub-workflow executions. When two workflows need to work in
parallel, start a second server on another port with its own
`STEALTHFOX_MCP_PORT` and profile folder, and give each workflow its own
endpoint.

## Keep it running

A schedule that fires at night needs a server that is already up. On Linux a
user service is enough:

```ini
# ~/.config/systemd/user/browser-mcp.service
[Unit]
Description=Browser MCP server

[Service]
Environment=STEALTHFOX_MCP_TRANSPORT=http
ExecStart=%h/.local/bin/uvx invisible-playwright-mcp
Restart=on-failure

[Install]
WantedBy=default.target
```

```bash
systemctl --user daemon-reload
systemctl --user enable --now browser-mcp
loginctl enable-linger "$USER"   # keep it running while logged out
```

The path to `uvx` is where uv's installer puts it by default; check yours with
`command -v uvx`.

## When n8n cannot connect

Two settings on the n8n side stand out. If n8n runs in a Linux container, start
the container with `--network host`, so that `127.0.0.1` inside it is the machine
where the server listens. And n8n has an outbound request guard, off by
default, switched on with `N8N_SSRF_PROTECTION_ENABLED`. When it is on, loopback
addresses are blocked until you allow this one:

```bash
export N8N_SSRF_ALLOWED_IP_RANGES=127.0.0.1/32
```

If the endpoint still fails, check that the server is running in the same
environment as n8n and that nothing else holds port `8766`.

## Conclusion

The connection is an HTTP server on the same machine and one node: Endpoint
`http://127.0.0.1:8766/mcp`, HTTP Streamable, no authentication, a longer
timeout, and a system message that says to call `browser_open` first. Keep in
mind that every workflow reaching that port shares the browsers behind it.

## Short answers to the questions that lead here

**Can n8n use an MCP server for browser automation?** Yes. The MCP Client Tool
node gives an AI Agent the tools of an MCP server it can reach over HTTP.

**What do I put in the MCP Client Tool node?** Endpoint
`http://127.0.0.1:8766/mcp`, Server Transport HTTP Streamable, Authentication
None.

**Why does the node not connect?** The usual causes are a missing `http://`, the
server started without `STEALTHFOX_MCP_TRANSPORT=http`, a container that cannot
see the host's loopback, or n8n's outbound guard.

**Does it work with n8n Cloud?** Not with a server on your own machine.

**Does the browser stay logged in between runs?** It does while the server runs,
and across restarts if `STEALTHFOX_PROFILE_DIR` points to a folder.

## Sources

All retrieved 2026-12-26.

- [n8n docs: MCP Client Tool](https://docs.n8n.io/integrations/builtin/cluster-nodes/sub-nodes/n8n-nodes-langchain.toolmcp),
  and the [node's source](https://github.com/n8n-io/n8n/tree/master/packages/@n8n/nodes-langchain/nodes/mcp),
  for the fields, the defaults and the URL handling.
- [n8n docs: Control concurrency](https://docs.n8n.io/deploy/host-n8n/configure-n8n/scaling/control-concurrency),
  for the production execution limit.
- [n8n's outbound guard settings](https://github.com/n8n-io/n8n/blob/master/packages/@n8n/config/src/configs/ssrf-protection.config.ts),
  for the variables and their defaults.
- [oss-invisible/playwright_mcp](https://github.com/oss-invisible/playwright_mcp) and
  [the MCP server page](mcp-server.md), for the transport variables, the tools
  and the engine download.

**See also:** [local or remote MCP server](local-vs-remote-mcp-server.md),
[running an agent on a schedule](run-ai-agent-on-a-schedule.md),
[what a second browser costs](what-a-second-browser-costs.md), and
[secrets in an agent task](secrets-in-an-agent-task.md).

---

*From the [invisible_playwright_mcp](https://github.com/oss-invisible/playwright_mcp) wiki.*
