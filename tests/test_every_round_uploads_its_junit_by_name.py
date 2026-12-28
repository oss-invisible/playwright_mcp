"""A release closes a defect on a test of this repository only if the junit of the round says that test passed, on every system.
So every pytest command of ci.yml writes a junit file, and its job uploads them under a name that ends in the system."""
import re
from pathlib import Path

import pytest

CI = Path(__file__).resolve().parents[1] / ".github" / "workflows" / "ci.yml"
#: One command that starts pytest, at the start of a line of a script or right after `run:`.
_PYTEST = re.compile(r"(?m)^\s*(?:- )?(?:run:\s*)?(?:python[0-9.]* -m )?(?:pytest|py\.test)(?:\s.*)?$")
_JUNIT = re.compile(r'--junitxml="\$\{\{ runner\.temp \}\}/junit/([\w.-]+\.xml)"')
_UPLOAD = "actions/upload-artifact@"
#: The junit folder, and the two lines that keep a dump out of a public artifact.
_FOLDER = re.compile(r"(?m)^          path: \|\n            \$\{\{ runner\.temp \}\}/junit/\n"
                     r"            !\$\{\{ runner\.temp \}\}/junit/\*\*/\*\.dmp\n"
                     r"            !\$\{\{ runner\.temp \}\}/junit/\*\*/\*\.mdmp$")
_MATRIX_SYSTEM = "${{ matrix.os == 'windows-latest' && 'windows' || 'linux' }}"
#: Its junit names its own cases and not the tests of the tree, so it goes up under its own name.
_NOT_A_ROUND_OF_THE_TESTS = {"regressions-prove"}


def _jobs(text):
    body = text.replace("\r\n", "\n").split("\njobs:\n", 1)[1]
    parts = re.split(r"(?m)^  ([A-Za-z0-9_-]+):\n", body)
    return dict(zip(parts[1::2], parts[2::2]))


def _steps(job):
    return re.split(r"(?m)^      - ", job)[1:]


def faults(text):
    found, names = [], []
    for job, body in _jobs(text).items():
        commands = _PYTEST.findall(body)
        if not commands or job in _NOT_A_ROUND_OF_THE_TESTS:
            continue
        files = []
        for command in commands:
            said = _JUNIT.findall(command)
            if len(said) != 1:
                found.append("%s: a pytest command writes no junit file: %s" % (job, command.strip()))
            files += said
        if len(files) != len(set(files)):
            found.append("%s: two commands write the same junit file" % job)
        uploads = [step for step in _steps(body) if _UPLOAD in step and _FOLDER.search(step)]
        if len(uploads) != 1:
            found.append("%s: %d steps upload the junit folder, and one must" % (job, len(uploads)))
            continue
        (step,) = uploads
        for line in ("if: always()", "overwrite: true", "if-no-files-found: error"):
            if not re.search(r"(?m)^\s+%s$" % re.escape(line), step) and not step.startswith(line + "\n"):
                found.append("%s: the upload of the junit folder lacks `%s`" % (job, line))
        if _steps(body).index(step) != len(_steps(body)) - 1:
            found.append("%s: a step follows the upload of the junit folder, and what it writes stays behind" % job)
        name = re.search(r"(?m)^          name: (mcp-junit-.+)$", step)
        if not name:
            found.append("%s: the artifact of the junit folder is not named mcp-junit-*" % job)
            continue
        name = name.group(1)
        names.append(name)
        matrix = re.search(r"(?m)^        os: \[ubuntu-latest, windows-latest\]$", body)
        ending = "-" + (_MATRIX_SYSTEM if matrix else "linux" if "\n    runs-on: ubuntu-latest\n" in "\n" + body else "?")
        if not name.endswith(ending):
            found.append("%s: the name %s does not end in the system the job runs on" % (job, name))
        if "python-version: [" in body and "${{ matrix.python-version }}" not in name:
            found.append("%s: one name for every python of the matrix" % job)
    if len(names) != len(set(names)):
        found.append("two jobs upload under one name")
    return found


def test_every_pytest_of_the_round_uploads_its_junit():
    assert faults(CI.read_text(encoding="utf-8")) == []


@pytest.mark.parametrize("old, new", [
    ('python -m pytest -q --junitxml="${{ runner.temp }}/junit/unit.xml"', "python -m pytest -q"),
    ('python -m pytest -q -m ui --junitxml="${{ runner.temp }}/junit/ui.xml"', "python -m pytest -q -m ui"),
    ("junit/ui.xml", "junit/tools.xml"),
    ("            ${{ runner.temp }}/junit/\n", "            dist/\n"),
    ("        if: always()\n", ""),
    ("name: mcp-junit-e2e-" + _MATRIX_SYSTEM, "name: mcp-junit-e2e"),
    ("name: mcp-junit-test-py${{ matrix.python-version }}-", "name: mcp-junit-test-"),
    ("\n  noreply-identity:\n", "\n  extra:\n    needs: short\n    runs-on: ubuntu-latest\n    steps:\n"
                                "      - run: python -m pytest -q\n\n  noreply-identity:\n"),
])
def test_a_round_that_leaves_a_result_behind_is_seen(old, new):
    text = CI.read_text(encoding="utf-8").replace("\r\n", "\n")
    assert old in text, "the case no longer describes ci.yml"
    assert faults(text.replace(old, new, 1)) != []


def test_a_reused_round_says_which_run_holds_its_junit():
    jobs = _jobs(CI.read_text(encoding="utf-8"))
    assert "\n      run: ${{ steps.route.outputs.run }}\n" in jobs["route"]
    steps = [step for step in _steps(jobs["gate"]) if "judged-by-run" in step]
    assert steps and all("needs.route.outputs.mode == 'reuse'" in step for step in steps)
    assert any(_UPLOAD in step and "name: judged-by-run\n" in step for step in steps)
    assert any('echo "$RUN" > judged-by-run.txt' in step and "RUN: ${{ needs.route.outputs.run }}" in step for step in steps)
