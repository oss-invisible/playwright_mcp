"""`run_node` counts the limit of a script from the moment `node` has started, and every script of the suite goes through it."""
from __future__ import annotations

import ast
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

from _node import run_node

TESTS = Path(__file__).resolve().parent
STARTED = "print('node-started', flush=True)\n"


def stand_in(body):
    """A command that stands for `node`: it reads the script from its input and then does `body`."""
    return (sys.executable, "-c", "import sys, time\nsys.stdin.buffer.read()\n" + body)


def test_the_time_a_start_takes_is_not_time_of_the_script():
    done = run_node("", script_s=2, command=stand_in("time.sleep(4)\n" + STARTED + "print('out')\n"))
    assert (done.returncode, done.stdout) == (0, "out\n")


def test_a_script_that_does_not_finish_is_ended():
    with pytest.raises(subprocess.TimeoutExpired):
        run_node("", script_s=1, command=stand_in(STARTED + "time.sleep(60)\n"))


def test_a_node_that_never_starts_is_ended_and_said():
    with pytest.raises(AssertionError, match="node did not start in 1 s"):
        run_node("", start_s=1, command=stand_in("time.sleep(60)\n"))


def test_a_script_node_refuses_keeps_its_exit_code_and_its_words():
    done = run_node("", command=stand_in("sys.stderr.write('SyntaxError')\nsys.exit(1)\n"))
    assert done.returncode == 1 and "SyntaxError" in done.stderr
    with pytest.raises(subprocess.CalledProcessError):
        run_node("", check=True, command=stand_in("sys.exit(1)\n"))


@pytest.mark.skipif(shutil.which("node") is None, reason="needs node")
def test_node_itself_runs_the_script_and_reports_a_throw():
    done = run_node("process.stdout.write('a'); process.stdout.write(require('path').basename('x/b'));")
    assert (done.returncode, done.stdout) == (0, "ab")
    thrown = run_node("throw new Error('the reason')")
    assert thrown.returncode != 0 and "the reason" in thrown.stderr


def own_launches(source):
    """The lines that start `node` through `subprocess` themselves. `node --check` with no limit is left: it cannot time out."""
    found = []
    for call in ast.walk(ast.parse(source)):
        if not (isinstance(call, ast.Call) and isinstance(call.func, ast.Attribute) and isinstance(call.func.value, ast.Name)
                and call.func.value.id == "subprocess" and call.args and isinstance(call.args[0], (ast.List, ast.Tuple))):
            continue
        words = call.args[0].elts
        first = words[0] if words else None
        if not (isinstance(first, ast.Name) and first.id.lower() == "node" or isinstance(first, ast.Constant) and first.value == "node"):
            continue
        parses_only = len(words) > 1 and isinstance(words[1], ast.Constant) and words[1].value == "--check"
        if not parses_only or any(keyword.arg == "timeout" for keyword in call.keywords):
            found.append(call.lineno)
    return found


def test_no_test_starts_node_by_itself():
    found = {path.relative_to(TESTS).as_posix(): own_launches(path.read_text(encoding="utf-8"))
             for path in TESTS.rglob("*.py") if path.name != "_node.py"}
    assert {name: lines for name, lines in found.items() if lines} == {}


@pytest.mark.parametrize("source", [
    'subprocess.run([NODE, "-e", js], timeout=30)',
    'subprocess.run([node, "-e", js])',
    'subprocess.Popen(["node", "script.js"])',
    'subprocess.run([NODE, "--check"], input=s, timeout=30)',
])
def test_a_launch_of_its_own_is_seen(source):
    assert own_launches(source) == [1]
