r"""Every test file is in a suite of a round, on Linux and on Windows.

A test file that no workflow runs checks nothing: it is green on the machine of whoever wrote it and silent on every
push. A file that runs on one system only is the same thing for the other one: the browser tests of this server ran on
Linux alone, so the one that was written for Windows ran in no round at all and nothing said so.

This repository has no list of suites; its rounds ARE its workflows, so what they run is DERIVED from the workflow
files. A command counts when it is a `pytest` command of a step, in the root of the repository, of a job that starts on
its own (a push, a pull request or the merge queue, or a workflow one of those calls). A file is in a round on a system
when such a command on a runner of that system reaches its path, selects at least one of its tests (`-m`, with the
`addopts` of pyproject.toml) and that test is not skipped by the module, class or function marks, read with the
environment the command runs in.

What is not read counts as not run, so the check errs towards red: a job or step conditioned on the runner or the
matrix, a path the shell computes, a skip condition that needs more than the system, the environment and the programs
of the runner or of an `npm install -g` line that comes before the command in its job.

The exceptions are in `ci/unrun-tests.json`, rows `{"file", "system", "why"}`, and the list may only SHRINK: a row that
`origin/main`'s copy lacks is red, and so is a row whose file is gone or runs now.
"""
from __future__ import annotations

import ast
import fnmatch
import json
import os
import re
import shlex
import subprocess
import tomllib
from dataclasses import dataclass
from pathlib import Path
from types import SimpleNamespace

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[1]
LIST = "ci/unrun-tests.json"
RULE = 'Rule: "every test file is in a suite of a round, on Linux and on Windows".'
SYSTEMS = ("linux", "windows")
AUTOMATIC = {"push", "pull_request", "merge_group"}
#: What a GitHub runner has on PATH that a skip condition of this suite asks for.
ON_EVERY_RUNNER = {"node"}
#: The npm packages a job installs that a skip condition of this suite asks for, and the program each one puts on PATH.
NPM_PROGRAMS = {"@anthropic-ai/claude-code": "claude", "@openai/codex": "codex"}
#: pytest's own defaults: what it collects (`python_files`) and where it does not look (`norecursedirs`).
TEST_FILE = ("test_*.py", "*_test.py")
SKIP_DIRS = (".*", "build", "dist", "venv", "node_modules", "__pycache__", "*.egg", "*.egg-info")
#: Options of pytest that take a value in the next token (the value is not a path).
VALUE_OPTIONS = {"-m", "-k", "-o", "-p", "-c", "-n", "-W", "--ignore", "--ignore-glob", "--deselect", "--junitxml",
                 "--rootdir", "--maxfail", "--timeout", "--tb", "--dist"}


@dataclass
class Command:
    """One `pytest` command of a workflow step, as far as it says what it runs and where."""
    where: str
    systems: set
    env: dict
    paths: list
    ignores: list
    mark: str | None
    programs: set

    def reaches(self, rel: str) -> bool:
        def under(base: str) -> bool:
            base = base.strip("/")
            return base in ("", ".") or rel == base or rel.startswith(base + "/")
        if any(under(i) or fnmatch.fnmatch(rel, i) for i in self.ignores):
            return False
        return any(under(p) for p in self.paths)


# ------------------------------------------------------------------------------------------------------------------
# The workflows.

def _automatic(specs: dict) -> set:
    """The workflows that start on their own, and the reusable ones they call."""
    def events(spec: dict) -> set:
        on = spec.get("on", spec.get(True))          # YAML 1.1 reads the key `on` as the boolean true
        return {on} if isinstance(on, str) else set(on or ())

    live = {name for name, spec in specs.items() if events(spec) & AUTOMATIC}
    while True:
        called = {str(job.get("uses")).rsplit("/", 1)[1] for name in live for job in (specs[name].get("jobs") or {}).values()
                  if str(job.get("uses", "")).startswith("./.github/workflows/")}
        if called & specs.keys() <= live:
            return live
        live |= called & specs.keys()


def _systems(job: dict) -> set:
    runs_on = job.get("runs-on")
    matrix = (job.get("strategy") or {}).get("matrix") or {}
    if runs_on == "${{ matrix.os }}" and "exclude" not in matrix:
        labels = list(matrix.get("os") or []) + [row.get("os") for row in matrix.get("include") or []]
    else:
        labels = [runs_on]
    return {system for label in labels for prefix, system in (("ubuntu-", "linux"), ("windows-", "windows"))
            if str(label).startswith(prefix)}


def _only_sometimes(node: dict) -> bool:
    condition = str(node.get("if", ""))
    return "runner." in condition or "matrix." in condition or node.get("continue-on-error") is True


def _tokens(line: str) -> list:
    lex = shlex.shlex(line, posix=True, punctuation_chars=True)
    lex.whitespace_split = True
    lex.commenters = "#"
    try:
        return list(lex)
    except ValueError:
        return line.split()


def _parse(line: str, ini: dict) -> dict | None:
    """The paths, ignores and marker expression of one shell line, or None when it runs no pytest."""
    tokens = _tokens(line)
    at = next((i for i, t in enumerate(tokens) if t == "pytest" and (i == 0 or tokens[i - 1] in ("-m", "("))), None)
    if at is None:
        return None
    args = []
    for token in tokens[at + 1:]:
        if token and all(c in "();<>|&" for c in token):
            break
        args.append(token)
    addopts = shlex.split(ini.get("addopts", "") or "")
    for i, arg in enumerate(args):
        if arg == "-o" and i + 1 < len(args) and args[i + 1].startswith("addopts="):
            addopts = shlex.split(args[i + 1].split("=", 1)[1])
    paths, ignores, mark, computed = [], [], None, False
    rest = iter(addopts + args)
    for arg in rest:
        name, equals, value = arg.partition("=") if arg.startswith("--") else (arg, "", "")
        if name in VALUE_OPTIONS:
            value = value if equals else next(rest, "")
            if name == "-m":
                mark = value
            elif name in ("--ignore", "--ignore-glob") or (name == "--deselect" and "::" not in value):
                ignores.append(value)
        elif arg.startswith("-"):
            pass
        elif "$" in arg or "{{" in arg:
            computed = True
        elif not arg.isdigit():                      # the `2` of a `2>&1` is a file descriptor, not a path
            paths.append(arg.split("::", 1)[0].removeprefix("./"))
    if not paths and not computed:
        paths = list(ini.get("testpaths") or ["."])
    env = dict(t.split("=", 1) for t in tokens[:at] if re.match(r"[A-Z_][A-Z0-9_]*=", t))
    return {"paths": paths, "ignores": ignores, "mark": mark, "env": env}


def _installed(line: str) -> set:
    """The programs of `NPM_PROGRAMS` that an `npm install -g` line puts on PATH."""
    tokens = _tokens(line)
    if tokens[:1] != ["npm"] or "-g" not in tokens or not {"install", "i"} & set(tokens):
        return set()
    return {NPM_PROGRAMS[name] for name in (t[:t.rfind("@")] if t.rfind("@") > 0 else t for t in tokens) if name in NPM_PROGRAMS}


def commands(root: Path) -> list:
    """Every pytest command that a job which starts on its own runs in the root of the repository."""
    pyproject = root / "pyproject.toml"
    ini = tomllib.loads(pyproject.read_text(encoding="utf-8")).get("tool", {}).get("pytest", {}).get("ini_options", {}) \
        if pyproject.is_file() else {}
    specs = {p.name: yaml.safe_load(p.read_text(encoding="utf-8")) or {} for p in sorted((root / ".github" / "workflows").glob("*.yml"))}
    found = []
    for name in sorted(_automatic(specs)):
        spec = specs[name]
        for job_id, job in (spec.get("jobs") or {}).items():
            systems = _systems(job)
            job_dir = ((job.get("defaults") or {}).get("run") or {}).get("working-directory")
            programs = set()                         # what the lines of the job read so far have installed
            for step in job.get("steps") or []:
                if (not step.get("run") or _only_sometimes(job) or _only_sometimes(step)
                        or step.get("working-directory", job_dir) not in (None, ".", "./")):
                    continue
                env = {k: str(v) for scope in (spec, job, step) for k, v in (scope.get("env") or {}).items()}
                for line in step["run"].replace("\\\n", " ").splitlines():
                    exported = re.match(r"\s*export\s+([A-Za-z_]\w*)=(.+)$", line)
                    if exported:
                        env[exported[1]] = exported[2].strip().strip("\"'")
                        continue
                    programs |= _installed(line)
                    parsed = _parse(line, ini)
                    if parsed:
                        found.append(Command(f".github/workflows/{name} job {job_id}", systems, {**env, **parsed.pop("env")},
                                             programs=set(programs), **parsed))
    return found


# ------------------------------------------------------------------------------------------------------------------
# The test files.

def files_of_tests(root: Path) -> list:
    out = []
    for here, dirs, files in os.walk(root):
        dirs[:] = [d for d in dirs if not any(fnmatch.fnmatch(d, p) for p in SKIP_DIRS)]
        out += [Path(here, f).relative_to(root).as_posix() for f in files if any(fnmatch.fnmatch(f, p) for p in TEST_FILE)]
    return sorted(out)


def cases_of(tree: ast.Module) -> list:
    """The marks of every test of a module, each as (name, call or None): the module's, the class's and its own."""
    aliases = {t.id: s.value for s in tree.body if isinstance(s, ast.Assign) for t in s.targets
               if isinstance(t, ast.Name) and t.id != "pytestmark"}

    def marks(node) -> list:
        if isinstance(node, (ast.List, ast.Tuple)):
            return [m for item in node.elts for m in marks(item)]
        if isinstance(node, ast.Name):
            return marks(aliases[node.id]) if node.id in aliases else []
        target = node.func if isinstance(node, ast.Call) else node
        if isinstance(target, ast.Attribute) and isinstance(target.value, ast.Attribute) and target.value.attr == "mark":
            return [(target.attr, node if isinstance(node, ast.Call) else None)]
        return []

    def of_body(body) -> list:
        return [m for s in body if isinstance(s, ast.Assign) and any(isinstance(t, ast.Name) and t.id == "pytestmark" for t in s.targets)
                for m in marks(s.value)]

    def walk(body, outer):
        for node in body:
            own = [m for d in getattr(node, "decorator_list", []) for m in marks(d)]
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and node.name.startswith("test"):
                yield outer + own
            elif isinstance(node, ast.ClassDef) and node.name.startswith("Test"):
                yield from walk(node.body, outer + own + of_body(node.body))

    return list(walk(tree.body, of_body(tree.body)))


def _runner(tree: ast.Module, system: str, env: dict, programs: set) -> dict:
    """The names a skip condition of this module can read on a runner of `system`: what the module assigns at its top,
    computed from a stand-in of `sys`, `os` and `shutil`."""
    windows = system == "windows"
    stand_ins = {
        "sys": SimpleNamespace(platform="win32" if windows else "linux"),
        "os": SimpleNamespace(name="nt" if windows else "posix", environ=dict(env), getenv=env.get,
                              path=SimpleNamespace(isdir=lambda p: not windows and str(p).startswith("/proc/"))),
        "shutil": SimpleNamespace(which=lambda name: name if name in ON_EVERY_RUNNER | programs else None),
    }
    names = {**stand_ins, "__builtins__": {"bool": bool, "str": str, "__import__": lambda name, *a, **k: stand_ins[name]}}
    for statement in tree.body:
        if isinstance(statement, ast.Assign) and all(isinstance(t, ast.Name) for t in statement.targets):
            try:
                value = eval(compile(ast.Expression(statement.value), "<module>", "eval"), names)
            except Exception:
                continue                             # not something a skip condition can need
            names.update({t.id: value for t in statement.targets})
    return names


def _skipped(marks: list, names: dict) -> bool:
    for mark, call in marks:
        if mark == "skip":
            return True
        if mark != "skipif" or call is None:
            continue
        for condition in call.args + [k.value for k in call.keywords if k.arg == "condition"]:
            try:
                if isinstance(condition, ast.Constant) and isinstance(condition.value, str):
                    condition = ast.parse(condition.value, mode="eval").body
                if eval(compile(ast.Expression(condition), "<skipif>", "eval"), names):
                    return True
            except Exception:
                return True                          # a condition this check cannot read is not a proof that it runs
    return False


def _selects(expression: str | None, markers: set) -> bool:
    if not (expression or "").strip():
        return True
    words = re.sub(r"[A-Za-z_]\w*", lambda m: m[0] if m[0] in ("and", "or", "not") else str(m[0] in markers), expression)
    return bool(eval(words, {"__builtins__": {}}))


def unrun(root: Path) -> dict:
    """{(file, system): why no round runs it there}."""
    found = commands(root)
    out = {}
    for rel in files_of_tests(root):
        tree = ast.parse((root / rel).read_text(encoding="utf-8"), filename=rel)
        cases = cases_of(tree)
        for system in SYSTEMS:
            reaching = [c for c in found if system in c.systems and c.reaches(rel)]
            if any(not cases or any(_selects(c.mark, {m for m, _ in case}) and not _skipped(case, names) for case in cases)
                   for c in reaching for names in [_runner(tree, system, c.env, c.programs)]):
                continue
            out[rel, system] = ("no pytest command of a job that starts on its own reaches its path there" if not reaching else
                                f"every one of its {len(cases)} test(s) is deselected or skipped in the {len(reaching)} command(s) "
                                f"that reach it ({', '.join(sorted({c.where for c in reaching}))})")
    return out


# ------------------------------------------------------------------------------------------------------------------
# The list of exceptions.

def main_rows(root: Path) -> list | None:
    """origin/main's copy of the list; None where it cannot be read (a shallow clone, or the change that creates it)."""
    shown = subprocess.run(["git", "-C", str(root), "show", f"origin/main:{LIST}"], capture_output=True, text=True, encoding="utf-8")
    return json.loads(shown.stdout) if shown.returncode == 0 else None


def problems(root: Path, rows, main) -> list:
    """One line per problem of the tree against its exceptions `rows` and main's `main` (None: no copy)."""
    if not isinstance(rows, list) or not all(isinstance(r, dict) for r in rows):
        return [f"{LIST}: not a JSON array of rows. Fix: write it as [{{\"file\", \"system\", \"why\"}}]. {RULE}"]
    out, missing, listed = [], unrun(root), set()
    kept = None if main is None else {(r.get("file"), r.get("system")) for r in main}
    for row in rows:
        key = row.get("file"), row.get("system")
        name = f"the row of {key[0]} on {key[1]}"
        if key[1] not in SYSTEMS or not str(row.get("why", "")).strip():
            out.append(f"{LIST}: {name} needs a system ({' or '.join(SYSTEMS)}) and a why. {RULE}")
        elif key in listed:
            out.append(f"{LIST}: {name} is repeated. Fix: one row. {RULE}")
        elif kept is not None and key not in kept:
            out.append(f"{LIST}: {name} is not in origin/main's copy. Fix: the list only shrinks; run the file in a round. {RULE}")
        elif key not in missing:
            out.append(f"{LIST}: {name} excuses nothing (the file is gone or runs now). Fix: remove the row. {RULE}")
        listed.add(key)
    out += [f"{file}: no round runs it on {system}: {why}. Fix: name it in a pytest command of a job on {system}, or delete it; "
            f"only a case that must stay goes in {LIST} with its why. {RULE}"
            for (file, system), why in sorted(missing.items()) if (file, system) not in listed]
    return out


def test_every_test_file_is_in_a_suite_of_a_round():
    rows = json.loads((ROOT / LIST).read_text(encoding="utf-8"))
    found = problems(ROOT, rows, main_rows(ROOT))
    assert not found, "\n" + "\n".join(found)


# ------------------------------------------------------------------------------------------------------------------
# The check on small trees: what it refuses and what it lets through.

PYPROJECT = "[tool.pytest.ini_options]\ntestpaths = [\"tests\"]\naddopts = \"-m 'not e2e'\"\n"
WORKFLOW = """\
name: ci
on: [push]
jobs:
  test:
    strategy:
      matrix:
        os: [ubuntu-latest, windows-latest]
    runs-on: ${{ matrix.os }}
    steps:
      - run: python -m pytest -q
  e2e:
    runs-on: ubuntu-latest
    steps:
      - run: |
          export STEALTHFOX_BINARY="$(engine fetch)"
          python -m pytest -q -m e2e tests/e2e
"""
PLAIN = "def test_a():\n    pass\n"
ENGINE = ("import os\nimport sys\nimport pytest\nBINARY = os.environ.get('STEALTHFOX_BINARY')\n"
          "pytestmark = [pytest.mark.e2e, pytest.mark.skipif(not BINARY, reason='engine')]\n" + PLAIN)


def _tree(tmp_path: Path, files: dict, **workflows) -> Path:
    for rel, body in {"pyproject.toml": PYPROJECT, **files,
                      **{f".github/workflows/{n}.yml": t for n, t in (workflows or {"ci": WORKFLOW}).items()}}.items():
        (tmp_path / rel).parent.mkdir(parents=True, exist_ok=True)
        (tmp_path / rel).write_text(body, encoding="utf-8")
    return tmp_path


def test_a_file_both_systems_run_is_clean_and_an_e2e_job_on_one_system_is_not(tmp_path):
    root = _tree(tmp_path, {"tests/test_plain.py": PLAIN, "tests/e2e/test_engine.py": ENGINE})
    assert list(unrun(root)) == [("tests/e2e/test_engine.py", "windows")]
    [line] = problems(root, [], None)
    assert line.startswith("tests/e2e/test_engine.py: no round runs it on windows: ") and "Fix: name it" in line


@pytest.mark.parametrize("gate", [
    "pytestmark = pytest.mark.skipif(sys.platform != 'win32', reason='r')\n",
    "pytestmark = pytest.mark.skipif(not os.environ.get('NOBODY_SETS_IT'), reason='r')\n",
    "needs = pytest.mark.skipif(shutil.which('a-client') is None, reason='r')\n\n@needs\n",
    "pytestmark = pytest.mark.skipif(not ask_somewhere(), reason='r')\n",
])
def test_a_skip_that_holds_on_a_runner_is_a_file_that_does_not_run_there(tmp_path, gate):
    root = _tree(tmp_path, {"tests/test_gated.py": "import os\nimport sys\nimport shutil\nimport pytest\n" + gate + PLAIN})
    assert ("tests/test_gated.py", "linux") in unrun(root)


def test_the_environment_of_the_command_opens_the_gate(tmp_path):
    body = "import os\nimport pytest\npytestmark = pytest.mark.skipif(os.environ.get('CHECK') != '1', reason='r')\n" + PLAIN
    named = WORKFLOW + "      - env:\n          CHECK: \"1\"\n        run: python -m pytest -q tests/test_gated.py\n"
    root = _tree(tmp_path, {"tests/test_gated.py": body}, ci=named)
    assert list(unrun(root)) == [("tests/test_gated.py", "windows")]


def test_a_program_the_job_installs_before_the_command_opens_the_gate(tmp_path):
    body = "import shutil\nimport pytest\nCLIENT = shutil.which('claude')\n" \
           "pytestmark = pytest.mark.skipif(CLIENT is None, reason='r')\n" + PLAIN
    install = "          npm install -g @anthropic-ai/claude-code@1.2.3\n"
    run = "          python -m pytest -q tests/test_client.py\n"
    for label, lines, left in (("before", install + run, []), ("after", run + install, ["linux", "windows"]),
                               ("none", run, ["linux", "windows"])):
        workflow = WORKFLOW.replace("      - run: python -m pytest -q\n", "      - run: |\n" + lines)
        root = _tree(tmp_path / label, {"tests/test_client.py": body}, ci=workflow)
        assert [system for _, system in unrun(root)] == left, label


def test_only_what_starts_on_its_own_and_is_not_conditioned_on_the_runner_counts(tmp_path):
    by_hand = WORKFLOW.replace("on: [push]", "on: [workflow_dispatch]")
    assert len(unrun(_tree(tmp_path / "hand", {"tests/test_plain.py": PLAIN}, ci=by_hand))) == 2
    some = WORKFLOW.replace("      - run: python -m pytest -q\n", "      - if: runner.os == 'Linux'\n        run: python -m pytest -q\n")
    assert len(unrun(_tree(tmp_path / "some", {"tests/test_plain.py": PLAIN}, ci=some))) == 2
    called = {"ci": "name: ci\non: [pull_request]\njobs:\n  short:\n    uses: ./.github/workflows/short.yml\n",
              "short": by_hand.replace("on: [workflow_dispatch]", "on:\n  workflow_call:")}
    assert unrun(_tree(tmp_path / "called", {"tests/test_plain.py": PLAIN}, **called)) == {}


def test_a_path_the_shell_computes_runs_nothing_and_a_test_outside_testpaths_neither(tmp_path):
    computed = WORKFLOW.replace("-m pytest -q\n", "-m pytest \"${FILES[@]}\" -q\n")
    assert len(unrun(_tree(tmp_path / "shell", {"tests/test_plain.py": PLAIN}, ci=computed))) == 2
    assert len(unrun(_tree(tmp_path / "outside", {"scripts/test_loose.py": PLAIN}))) == 2


def test_the_exceptions_excuse_only_what_they_say_why_for_and_only_shrink(tmp_path):
    root = _tree(tmp_path, {"tests/test_plain.py": PLAIN, "tests/e2e/test_engine.py": ENGINE})
    row = {"file": "tests/e2e/test_engine.py", "system": "windows", "why": "a reason"}
    assert problems(root, [row], None) == []
    assert problems(root, [row], [row]) == []
    assert "not in origin/main's copy" in problems(root, [row], [])[0]
    assert "needs a system" in problems(root, [{**row, "why": " "}], None)[0]
    assert "is repeated" in problems(root, [row, row], None)[0]
    assert "excuses nothing" in problems(root, [row, {**row, "system": "linux"}], None)[0]
    assert "not a JSON array" in problems(root, {}, None)[0]
