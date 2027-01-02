# Contributing to invisible_playwright_mcp

## What lives here

The `invisible_playwright_mcp` package: the two-pane interface, the loop that turns a sentence into browser actions,
the command line around both, and, under `invisible_playwright_mcp.mcp`, the MCP server the interface drives.

The interface does not drive Firefox directly: it talks to the MCP server with the same tools any other client gets.
It has no privileged path to the page, so a browser capability it needs is one every client gets, or it does not exist.

## Where things go

- the page, the conversation, the step list, the model's behaviour: **here**
- a tool that returns the wrong thing, or a click that does not land: **here**, in `src/invisible_playwright_mcp/mcp`
- the browser failing to start, a proxy not used, a timezone that does not match the exit country:
  [invisible_playwright](https://github.com/oss-invisible/playwright) (wrapper, launcher, pinned browser) or
  [invisible_core](https://github.com/oss-invisible/core) (seed to fingerprint to preferences, proxy, geolocation)
- a detector spotting the browser: almost always the engine, not this repository

If you are not sure, open the issue here and it will be moved.

## Development setup

```bash
git clone https://github.com/oss-invisible/playwright_mcp.git
cd playwright_mcp
uv venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
uv pip install -e ".[test]"
```

Python 3.11 or newer, Windows or Linux. No key is needed to run the tests. The interface
(`invisible-playwright-mcp ui`) needs an OpenRouter key (`--openrouter-key` or `OPENROUTER_API_KEY`) and does not
start without one.

## Running the tests

```bash
pytest                            # the default selection, no browser, seconds
pytest -m ui                      # drives a REAL browser through a REAL server
pytest -m e2e tests/mcp_server    # the server's browser tests; the engine is downloaded on first use
```

The `ui` tests are slow and run one at a time on an otherwise idle machine: two browser benches on one machine produce
noise with numbers on them. They assert what happened INSIDE the page, never what a tool said about itself: a tool
that answers "clicked #go" while nothing moved is the failure they exist to catch.

## Pull requests

Fork, branch, open the pull request against `main`: it is the one branch. Keep it to one change and say what a reader
can do afterwards that they could not do before. If you change what the interface shows, include a screenshot.

The required check is `gate`, in `.github/workflows/ci.yml`, and it waits for every job of that file. Every round
starts with the short check (`.github/workflows/short.yml`: the rules of the workflows, lint, language, content,
claims, the wiki, the install instructions and the versions), and every job that proves something waits for it. A
push to a branch without a pull request runs that check and the test files the branch changes, and nothing else. A
push of `main` with the same tree, images and dependency versions as a green pull request run reuses its verdict and
runs only the checks of what the tree does not hold: the package index, the tags and the commits. No workflow runs on
a schedule.

## Releases

A version is proved on a line and published by promoting the files of that proof.

- A push to `engine/firefox-N` runs the whole of `ci.yml` against the engine named by the line, builds the
  wheel and sdist once, and `gate` signs its verdict on them.
- A push to `release/N.x`, or a start by hand on that branch, runs `publish.yml`: a push to `main` publishes nothing.
  It builds nothing for PyPI: it uploads the files signed for the same tree, once the engine they were proved on is
  published and no known defect is open.
- The tag `v<version>` and the release page, with the bundles, are cut after the upload. If only that job is red,
  the package is on PyPI: run `publish.yml` by hand from the release branch and it redoes them.
- `publish-dry-run.yml` walks the same road on a pull request that touches it, without the upload, the registry
  entry, the tag and the release. It is not part of `gate`.
- `ci/engine-candidate.json` lives on an engine line only, and leaves `main` in a pull
  request right after the upload: `tests/test_the_engine_pointer_lives_only_on_a_line.py` holds it.

## Opening an issue

Use one of the [templates](https://github.com/oss-invisible/playwright_mcp/issues/new/choose), after searching the
open and closed issues. For a bug, give the exact commands you ran and what happened instead of what you expected,
your OS, your Python version and whether you were running the interface (`ui`) or the MCP server.

Do not report a security problem in a public issue, and never paste an OpenRouter key into one: if you have, rotate it
before anything else.

## Licence

By contributing you agree that your contribution is licensed under the MIT
licence, which is the licence in [LICENSE](../LICENSE). Everything received
before 2 September 2026 was contributed under AGPL-3.0 and stays under it: a
licence already granted is not withdrawn by changing that file.

Participation is covered by the [Code of Conduct](CODE_OF_CONDUCT.md).
