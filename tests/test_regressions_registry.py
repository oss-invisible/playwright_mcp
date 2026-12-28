"""Every row of `ci/regressions.json` names a test that CI runs.

A row says: this defect was fixed by this commit, and this test fails without
the fix. A row that names a test no job runs proves nothing, so the names are
checked against what the selections of `.github/workflows/ci.yml` collect,
asked of pytest itself rather than guessed from the files.

A row looks like this:

    {"test": "tests/mcp_server/test_x.py::test_the_thing",
     "defect": "what was wrong, in one sentence",
     "fix": "oss-invisible/playwright_mcp@<40 hex of the fix>",
     "added": "2026-12-26",
     "pr": "oss-invisible/playwright_mcp#<number>"}
"""
from __future__ import annotations

import datetime
import json
import pathlib
import re
import subprocess
import sys

import pytest

ROOT = pathlib.Path(__file__).resolve().parents[1]
REGISTRY = ROOT / "ci" / "regressions.json"
WORKFLOW = ROOT / ".github" / "workflows" / "ci.yml"

KEYS = {"test", "defect", "fix", "added", "pr"}
FIX = re.compile(r"oss-invisible/playwright_mcp@[0-9a-f]{40}")
PR = re.compile(r"oss-invisible/playwright_mcp#[1-9][0-9]*")

#: What CI runs: the command in the workflow, and the arguments that collect the same tests.
SELECTIONS = {
    "python -m pytest -q": ("-m", "not ui and not e2e"),  # the `addopts` of pyproject.toml
    "python -m pytest -q -m e2e tests/mcp_server": ("-m", "e2e", "tests/mcp_server"),
    "python -m pytest -q -m ui": ("-m", "ui"),
}


def _collected(*args: str) -> set[str]:
    run = subprocess.run(
        [sys.executable, "-m", "pytest", "--collect-only", "-q", "-p", "no:cacheprovider", *args],
        cwd=ROOT, capture_output=True, text=True, encoding="utf-8", errors="replace")
    # 5 is "nothing selected", which `skip or xfail` may answer.
    assert run.returncode in (0, 5), run.stdout[-3000:] + run.stderr[-3000:]
    return {line.strip() for line in run.stdout.splitlines() if line.startswith("tests/") and "::" in line}


def _named(test: str, ids: set[str]) -> bool:
    return test in ids or any(one.startswith(test + "[") for one in ids)


def _is_a_date(text: str) -> bool:
    try:
        return datetime.date.fromisoformat(text).isoformat() == text
    except ValueError:
        return False


def problems(rows: object, runs: set[str], never_proves: set[str]) -> list[str]:
    """What is wrong with the registry, one line each."""
    if not isinstance(rows, list):
        return ["the registry is not a list"]
    out, seen = [], set()
    for number, row in enumerate(rows):
        if not isinstance(row, dict) or set(row) != KEYS or not all(
                isinstance(value, str) and value.strip() for value in row.values()):
            out.append(f"row {number} does not hold exactly {sorted(KEYS)} as non-empty strings")
            continue
        test = row["test"]
        if test in seen:
            out.append(f"{test}: registered twice")
        seen.add(test)
        if not _named(test, runs):
            out.append(f"{test}: no CI selection collects it")
        elif _named(test, never_proves):
            out.append(f"{test}: marked skip or xfail, so it never fails")
        if not FIX.fullmatch(row["fix"]):
            out.append(f"{test}: fix is not oss-invisible/playwright_mcp@<40 hex>")
        if not PR.fullmatch(row["pr"]):
            out.append(f"{test}: pr is not oss-invisible/playwright_mcp#<number>")
        if not _is_a_date(row["added"]):
            out.append(f"{test}: added is not a YYYY-MM-DD date")
    return out


@pytest.fixture(scope="module")
def runs() -> set[str]:
    return set().union(*(_collected(*args) for args in SELECTIONS.values()))


def test_every_registered_regression_is_a_test_ci_runs(runs):
    rows = json.loads(REGISTRY.read_text(encoding="utf-8"))
    assert problems(rows, runs, _collected("-m", "skip or xfail")) == []


def test_the_selections_are_the_ones_the_workflow_runs(runs):
    # Where a command writes its junit changes nothing of what it collects.
    lines = {re.sub(r' --junitxml="[^"]*"', "", line.strip()) for line in WORKFLOW.read_text(encoding="utf-8").splitlines()}
    assert set(SELECTIONS) <= lines
    # The collection really answers: this test is in the default selection, a
    # browser test is in another.
    assert "tests/test_regressions_registry.py::test_the_selections_are_the_ones_the_workflow_runs" in runs
    assert any(one.startswith("tests/test_ui_drive.py::") for one in runs)


RUNS = {"tests/a.py::test_runs", "tests/a.py::test_cases[1]", "tests/a.py::test_never"}
NEVER = {"tests/a.py::test_never"}
ROW = {"test": "tests/a.py::test_runs", "defect": "it was wrong",
       "fix": "oss-invisible/playwright_mcp@" + "a" * 40,
       "added": "2026-12-26", "pr": "oss-invisible/playwright_mcp#1"}


def test_a_row_of_a_test_that_runs_is_accepted():
    assert problems([ROW, dict(ROW, test="tests/a.py::test_cases")], RUNS, NEVER) == []


@pytest.mark.parametrize("rows, said", [
    ({}, "not a list"),
    ([{k: v for k, v in ROW.items() if k != "fix"}], "does not hold exactly"),
    ([dict(ROW, note="x")], "does not hold exactly"),
    ([dict(ROW, defect=" ")], "does not hold exactly"),
    ([ROW, ROW], "registered twice"),
    ([dict(ROW, test="tests/a.py::test_absent")], "no CI selection collects it"),
    ([dict(ROW, test="tests/a.py::test_run")], "no CI selection collects it"),
    ([dict(ROW, test="tests/a.py")], "no CI selection collects it"),
    ([dict(ROW, test="tests/a.py::test_never")], "marked skip or xfail"),
    ([dict(ROW, fix="a" * 40)], "fix is not"),
    ([dict(ROW, pr="#1")], "pr is not"),
    ([dict(ROW, added="26/12/2026")], "added is not"),
])
def test_a_row_that_proves_nothing_is_refused(rows, said):
    assert any(said in line for line in problems(rows, RUNS, NEVER))
