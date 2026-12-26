---
title: "Claude Desktop MCP: side-by-side configuration is incorrect"
description: "Under Claude Desktop on Windows, a program downloaded into AppData may not start (14001). Launch it from its real path, os.path.realpath."
parent: "Using the Agent"
nav_order: 105
---

# Claude Desktop MCP: side-by-side configuration is incorrect

Error 14001 inside a Claude Desktop MCP server on Windows can mean that the program the server downloaded is not really where its path says. Claude Desktop is a packaged (MSIX) app, so new files under AppData are redirected into the package's own folder. Launch the program from `os.path.realpath(path)` and it starts.

```
[Errno 14001] ... side-by-side configuration is incorrect
```

The Windows text behind the number is: "The application has failed to start because its side-by-side configuration is incorrect. Please see the application event log or use the command-line sxstrace.exe tool for more detail."

## Why the usual advice misses it

Error 14001 is `ERROR_SXS_CANT_GEN_ACTCTX`: Windows could not build the activation context a program asks for in its manifest. The common fixes are installing a Visual C++ runtime or reinstalling a damaged program. Neither helps when the files are complete and the same executable starts from another folder.

That is the signature to look for. The program runs fine from a terminal, or from a test harness, and fails only when an MCP server started by Claude Desktop launches it. A second sign is where it lives: under `%LOCALAPPDATA%` or `%APPDATA%`.

Our MCP server drives a Firefox it downloads on first use. Under Claude Desktop on Windows, the first `browser_open` of every session failed with 14001, and every tool call after it said the browser was not open.

## What a packaged app does to AppData

Claude Desktop on Windows is distributed as an MSIX package, and the processes it starts run inside that package, including your MCP server. Microsoft describes the file system behaviour for Windows 10 1903 and later: newly created files and folders in the user's AppData folder are written to a private per-user, per-app location, and merged at run time so that they appear in the real AppData location.

So your server downloads an engine to `C:\Users\you\AppData\Local\...`, lists the folder, sees every file, and hashes them successfully. On disk they are under `AppData\Local\Packages\<package>\LocalCache`. The merge is a view that the packaged process gets.

The same applies to the Python from the Microsoft Store, which is also packaged.

## Why the launch fails when the reads succeed

`CreateProcessW` accepts the AppData path, and then Windows has to resolve the assemblies the executable declares. `firefox.exe` declares `mozglue`, and Windows looks for it against the directory as it really is, outside the redirection. It is not there, so the activation context cannot be built. A retail Firefox installed the same way fails the same way, so the archive is not damaged.

Any program with a side-by-side manifest that points to a neighbouring DLL is exposed to this. A program that depends on nothing of that kind is not.

## The fix: ask the file system for the real path

`os.path.realpath` opens the file and asks Windows where it is, which returns the `LocalCache` path. Launch that one:

```python
import os
import subprocess

exe = os.path.join(cache_dir, "firefox", "firefox.exe")
subprocess.Popen([os.path.realpath(exe), "--version"])
```

Outside a package it points at the same file, so there is no need to detect Claude Desktop. Apply it in the one function every launch goes through, not in the downloader: a user can also hand you their own binary path. We put it in the engine check of [`invisible-core`](https://github.com/oss-invisible/core/commit/43bf1a45e2c1cc5c164f85ef283933d9b076478a), which returns the resolved path (`seal.py`, line 672).

We test it in CI by registering a minimal full-trust package on a Windows runner and starting the probe as its first process. The probe downloads into a redirected cache and launches, and it also requires the unresolved path to still fail with 14001, so a green run cannot come from a runner where nothing was redirected.

## If you only use the server

Our server picked up the fix with `invisible-core` 34.30.0, so any current release has it. If you still see 14001, the likely reason is an old environment that was never resolved again. `uvx` keeps what it resolved the first time. Ask for the newest release once, which also refreshes the cache, or read [uvx runs an old version](uvx-runs-an-old-version-of-an-mcp-server.md):

```
uvx invisible-playwright-mcp@latest
```

For a server that is not ours, ask its authors to resolve the path before launching. As a workaround, point its download folder outside AppData if it has a setting for that. Stock Playwright has one, `PLAYWRIGHT_BROWSERS_PATH`, and a folder in your user profile outside AppData is not redirected.

## Conclusion

A 14001 that appears only under Claude Desktop is often a path problem rather than a broken install. Check whether the program lives under AppData, resolve the path with `os.path.realpath`, and launch from the result. If you ship a server that downloads binaries, test it inside a package before your users do.

## Short answers to the questions that lead here

**What does error 14001 mean for an MCP server?** Windows could not set up the program's side-by-side assemblies. Under Claude Desktop, the common cause is a download redirected out of AppData.

**Why does the same server work in Claude Code or a terminal?** Those processes are not inside the Claude Desktop package, so AppData is the real AppData.

**Do I need to reinstall the Visual C++ runtime?** Not if the program starts from its real path. That test takes one line of Python.

**Does it only affect Firefox?** No. Any downloaded program whose manifest points at a DLL beside it can fail this way.

## Sources

Read on 2026-12-26: Microsoft Learn, [how packaged desktop apps run on Windows](https://learn.microsoft.com/en-us/windows/msix/desktop/desktop-to-uwp-behind-the-scenes) and [system error codes 12000-15999](https://learn.microsoft.com/en-us/windows/win32/debug/system-error-codes--12000-15999-); Playwright's [browser management documentation](https://playwright.dev/python/docs/browsers); the `invisible-core` commit above; and this server's commit [f70bfec](https://github.com/oss-invisible/playwright_mcp/commit/f70bfecf14efa60797aed499afc9390331875ebd).

**See also:** [Claude Desktop controlling a browser](how-to-let-claude-desktop-control-a-browser.md), [the MCP server](mcp-server.md), [local or remote MCP server](local-vs-remote-mcp-server.md), [uvx runs an old version](uvx-runs-an-old-version-of-an-mcp-server.md).

*Written while maintaining [invisible_playwright](https://github.com/oss-invisible/playwright), a Firefox patched at the C++ level, driven through Playwright's API.*
