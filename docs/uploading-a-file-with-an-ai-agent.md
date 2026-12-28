---
title: "Uploading a file with an AI agent"
description: "The agent attaches local files to a file input with browser_upload_files, from folders you name. What it clicks, what it refuses, and the messages you get."
parent: "Using the Agent"
nav_order: 73
---

# Uploading a file with an AI agent

An agent using this server can attach a local file to a page's file input with
`browser_upload_files`, but only from folders you have named. Until you name one,
uploads are off.

## Turn it on first

Set `INVISIBLE_MCP_UPLOAD_DIRS` to the folders files may come from, separated by
`;` on Windows and `:` elsewhere. It goes under `env` on the server entry in your
client's config:

```json
{
  "mcpServers": {
    "stealth": {
      "command": "uvx",
      "args": ["invisible-playwright-mcp"],
      "env": {
        "INVISIBLE_MCP_UPLOAD_DIRS": "/home/me/agent-uploads"
      }
    }
  }
}
```

The paths are on the machine that runs the server, not on the one where you are
typing. Each entry must be absolute and must be a real folder: an entry that does
not exist, or that is a link to somewhere else, turns uploads off with the reason.

The browser takes commands only with your personal key, and a key turns
[tracking](https://github.com/oss-invisible/playwright/blob/main/docs/tracking.md) on. Get it once per machine, in a terminal:
`uvx invisible-playwright-mcp key`.

A folder that holds only the files for the task is the right choice. The model
picking paths is reading pages while it does it, and a page can ask it for
anything.

## What the call does

```
browser_snapshot         -> {"tag": "input", "type": "file", "selector": "#cv", ...}
browser_upload_files     selector: "#cv"
                         paths: ["/home/me/agent-uploads/resume.pdf"]
                      -> attached 1 file to #cv (picked in the file chooser): resume.pdf
```

The server clicks what opens the file chooser, with the real pointer, and answers
the chooser with your paths after the time a person takes to pick a file. The
page gets the same `input` and `change` events it would from a person. No system
dialog ever appears on screen.

The `selector` can be the `<input type="file">` itself, or the button or label
that opens it. A hidden input is opened through its label. A see-through input
laid over a drop zone is clicked where the pointer lands. If there is neither,
you are asked for the button that opens it, because files are never pushed into
an input no click opened.

## What it refuses

| Situation | What you get |
|---|---|
| No folder listed | `uploads are off: INVISIBLE_MCP_UPLOAD_DIRS names no directory files may be uploaded from` |
| Path outside the listed folders | `... is not inside a directory uploads may come from` |
| A name starting with a dot below the folder (`.ssh`, `.env`, `.git`) | refused, those hold keys more often than documents |
| Two files into an input without `multiple` | `... takes one file; upload them one at a time` |
| The click opens no chooser | `clicking ... opened no file chooser. Give the selector of the <input type=file>, or of the button or label that opens it` |

Size limits are 50 MB a file, 20 files a call and 100 MB per call altogether.

If the answer adds that the input is empty again, the page uploads on change and
then clears the field. Check the page for the file rather than the input.

## Write the task so it checks

The call says the input took the files. It does not say the server accepted
them, so ask for the evidence the page gives: the file name in the list, a
preview, a success line. A form that validates size or type often rejects the file
after it was attached, with a message nobody reads unless the task asks.

Keep the final submit yourself for anything that matters, as
[filling out a form with an AI agent](ai-agent-fill-out-forms.md) argues: the
upload is one more field to review.

## Do not work around it

`browser_click` on a file input does not open the system's file window, because
the chooser is intercepted for the life of the page. Setting the files from
script with `browser_evaluate` is the other thing people reach for, and the
upload tool's own description tells the model never to do it: script has no
access to your disk, and a file put there from script was never picked by anyone.

A step the tool cannot do is better reported than improvised. Say in the task
what should happen when an upload is refused, as in
[giving an AI browser agent a stopping condition](giving-an-ai-agent-a-stopping-condition.md).

## Short answers to the questions that lead here

**Can an AI agent upload a file?** With this server, yes, through
`browser_upload_files`, from folders listed in `INVISIBLE_MCP_UPLOAD_DIRS`.

**Why does it say uploads are off?** No folder is listed. That is the default.

**Can it upload from my whole disk?** Only if you list the disk, which you should
not do. Each path has to sit inside a listed folder, with no dot-named folder or
file below it.

**Does it work when the input is hidden behind a button?** Yes. Give the selector
of the button or label, or the input itself if it has a label.

**How do I know the file arrived?** Read what the page shows after the upload.
The tool reports what the input held, not what the server did with it.

**See also:**
[what a page snapshot costs, per control](what-a-page-snapshot-costs.md), for
where the selector comes from,
[using an AI agent to download invoices from portals](ai-agent-download-invoices.md)
for files going the other way, and
[keeping an AI browser agent out of destructive actions](keeping-an-ai-agent-out-of-destructive-actions.md).

## Sources

- The tool, its parameters, the limits and every refusal quoted here are read from the server source on 2026-12-26 (`mcp/actions.py`, `mcp/server.py`, `mcp/session.py`). The example output is the shape of the tool's answer with illustrative paths, not a recorded run.
- The settings table on [the MCP server page](mcp-server.md) documents the same variable.

---

*An upload is the one place where the agent reaches from your disk into a web
page, so the list of folders is yours to write.*
