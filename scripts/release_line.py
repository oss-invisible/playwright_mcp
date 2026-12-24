"""The step of a release that nobody takes by hand: cut the tag.

`decide` runs in release-line.yml when a round of a commit of main has finished green. A commit asks for a release when
its version is not on the index: the pull request that raises the number is the request. The tag is cut only when every
round of that commit is green; the workflow then creates it and starts publish.yml on it, which judges its own gates as
for any tag. This repository keeps no ledger, so nothing is written back.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
import urllib.error
import urllib.request
from pathlib import Path

#: The workflows whose run on the commit must be green before its tag is cut.
ROUNDS = (".github/workflows/ci.yml", ".github/workflows/content-gates.yml")
#: What to do when a version already has its tag and did not reach the index.
RAISE = "If its publish.yml run was red, raise the number: a tagged version is never reused."


class Refused(Exception):
    """The state needs a person: the step is red."""


def decide(*, sha: str, version: str, on_index: bool, tag_commit: str | None, tag_is_ancestor: bool) -> tuple[bool, str]:
    """(asked, why): does this commit ask for a release. Pure: every fact is an argument."""
    if on_index:
        return False, f"{version} is on the index: nothing to release"
    if tag_commit not in (None, sha):
        if tag_is_ancestor:
            return False, f"the tag v{version} was cut at {tag_commit}, before this commit: its publish.yml run answers for it. {RAISE}"
        raise Refused(f"the tag v{version} is on {tag_commit}, which is not in this line, and {version} is not on the index. {RAISE}")
    return True, f"{version} is not on the index"


def rounds_are_green(runs: list, required: tuple = ROUNDS) -> tuple[bool, str]:
    """(ready, why) from the workflow runs of one commit. A round that did not run is refused, not passed."""
    waiting, red = [], []
    for path in required:
        ours = [r for r in runs if r.get("path", "").split("@")[0] == path and r.get("event") != "pull_request"]
        if not ours:
            raise Refused(f"a release is asked and {path} has not run on this commit")
        last = max(ours, key=lambda r: (r["created_at"], r["id"]))
        if last["status"] != "completed":
            waiting.append(path)
        elif last["conclusion"] != "success":
            red.append(f"{path}: {last['conclusion']}")
    if red:
        return False, f"not published, a round of this commit is not green ({', '.join(red)})"
    if waiting:
        return False, f"not yet: {', '.join(waiting)} is still running, its end asks again"
    return True, "every round of this commit is green"


def git(*args: str) -> str:
    done = subprocess.run(["git", *args], capture_output=True, text=True, check=False)
    return done.stdout.strip() if done.returncode == 0 else ""


def gh(*args: str) -> str:
    done = subprocess.run(["gh", *args], capture_output=True, text=True, check=False)
    if done.returncode:
        raise Refused(f"gh {' '.join(args)}: {done.stderr.strip()}")
    return done.stdout.strip()


def is_ancestor(commit: str, of: str) -> bool:
    return subprocess.run(["git", "merge-base", "--is-ancestor", commit, of], check=False).returncode == 0


def pyproject_field(name: str) -> str:
    found = re.search(rf'^{name} = "([^"]+)"', Path("pyproject.toml").read_text(encoding="utf-8"), re.M)
    if found is None:
        raise Refused(f"pyproject.toml has no {name}")
    return found.group(1)


def is_on_index(package: str, version: str) -> bool:
    try:
        with urllib.request.urlopen(f"https://pypi.org/pypi/{package}/{version}/json", timeout=60):
            return True
    except urllib.error.HTTPError as exc:
        if exc.code == 404:
            return False
        raise Refused(f"the index answered {exc.code} for {package} {version}") from exc
    except OSError as exc:
        raise Refused(f"the index was not read ({exc})") from exc


def answer(**values: str) -> None:
    text = "".join(f"{k}={v}\n" for k, v in values.items())
    print(text, end="")
    out = os.environ.get("GITHUB_OUTPUT")
    if out:
        with open(out, "a", encoding="utf-8") as fh:
            fh.write(text)


def cmd_decide(args) -> None:
    package, version = pyproject_field("name"), pyproject_field("version")
    tag = f"v{version}"
    commit = git("rev-parse", "--verify", "--quiet", f"refs/tags/{tag}^{{commit}}") or None
    asked, why = decide(sha=args.sha, version=version, on_index=is_on_index(package, version), tag_commit=commit,
                        tag_is_ancestor=bool(commit) and is_ancestor(commit, args.sha))
    print(why)
    if asked:
        found = gh("api", f"repos/{os.environ['GITHUB_REPOSITORY']}/actions/runs?head_sha={args.sha}&per_page=100")
        page = json.loads(found)
        if page["total_count"] != len(page["workflow_runs"]):
            raise Refused(f"the commit has {page['total_count']} runs and {len(page['workflow_runs'])} were read")
        asked, why = rounds_are_green(page["workflow_runs"])
        print(why)
    answer(tag=tag if asked else "")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    sub = ap.add_subparsers(dest="cmd", required=True)
    d = sub.add_parser("decide")
    d.add_argument("--sha", required=True)
    args = ap.parse_args(argv)
    try:
        cmd_decide(args)
    except Refused as why:
        print(f"::error::{why}")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
