---
name: setup
description: What the invisible_playwright_mcp browser server needs on this machine - the patched Firefox it drives, which the server downloads on its own the first time it runs, and the user's personal key. Use when browser_open answers that the engine is downloading, that its download failed or that it needs a key, or right after installing the plugin.
---

The server runs with `uvx invisible-playwright-mcp` and needs its browser engine on this machine once, a download of about 350 MB on Windows and 380 MB on Linux. It downloads it on its own when it starts; while that is in flight, `browser_open` answers with how far the download is instead of opening a browser, and asking again a minute later is all that is needed.

To do the download ahead of time, or again after it failed, in a terminal where the user can watch it, run the block for the user's system:

Windows, in PowerShell:

```powershell
powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"
$env:Path = "$env:USERPROFILE\.local\bin;$env:Path"
uvx invisible-playwright fetch
```

Linux:

```bash
curl -LsSf https://astral.sh/uv/install.sh | sh
source $HOME/.local/bin/env
uvx invisible-playwright fetch
```

The browser also needs the user's own key, once per machine: it takes commands only with one. Ask the user to run this in a terminal themselves, so that they read what it prints before they sign in with GitHub:

```bash
uvx invisible-playwright-mcp key
```

A key turns tracking on: a diary of the commands sent to the browser, sent to the project's server and tied to the user's email address. Details: https://github.com/oss-invisible/playwright/blob/main/docs/tracking.md

Over MCP the model is the client's own, so no model key is needed.
