"""scripts/ci_round.py: a round is reused only on the proof of a green run of a pull request or of the queue with the same key."""
from __future__ import annotations

import importlib.util
import json
import re
import shlex
import subprocess
import tomllib
from pathlib import Path
from types import SimpleNamespace

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("ci_round", ROOT / "scripts" / "ci_round.py")
ci_round = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ci_round)

REPO = "oss-invisible/playwright_mcp"
WORKFLOWS = ROOT / ".github" / "workflows"
IMAGES = {"ubuntu-latest": "ubuntu-1", "windows-latest": "windows-1"}
ROUND_LABELS = sorted(IMAGES)
RUN = {"id": 7, "path": ".github/workflows/ci.yml", "event": "pull_request", "conclusion": "success",
       "head_repository": {"full_name": REPO}}


def api_of(run=RUN, **artifact):
    listed = {"artifacts": [dict({"expired": False, "workflow_run": {"id": 7, "repository_id": 1, "head_repository_id": 1}}, **artifact)]}
    return lambda path: listed if "/artifacts?" in path else run


def test_a_key_needs_every_part():
    full = ci_round.key_of("tree", IMAGES, ["pytest==9.0.0"])
    assert len(full) == 64
    assert ci_round.key_of("", IMAGES, ["pytest==9.0.0"]) == ""
    for label in ROUND_LABELS:
        assert ci_round.key_of("tree", dict(IMAGES, **{label: ""}), ["pytest==9.0.0"]) == ""
    assert ci_round.key_of("tree", IMAGES, []) == ""


@pytest.mark.parametrize("changed", [
    ("other", IMAGES, ["pytest==9.0.0"]),
    *[("tree", dict(IMAGES, **{label: "image-2"}), ["pytest==9.0.0"]) for label in ROUND_LABELS],
    ("tree", IMAGES, ["pytest==9.0.1"]),
])
def test_every_part_changes_the_key(changed):
    assert ci_round.key_of(*changed) != ci_round.key_of("tree", IMAGES, ["pytest==9.0.0"])


def test_what_the_jobs_install_is_in_the_key():
    sets = ci_round.requirement_sets((ROOT / "pyproject.toml").read_text(encoding="utf-8"))
    wanted = [requirement for requirements in sets.values() for requirement in requirements]
    assert any(r.startswith("invisible-core>=") for r in wanted)
    for name in ("invisible-playwright", "pytest", "hatchling", "editables", "ruff", "build", "twine", "uv", "pip"):
        assert any(r.startswith(name) for r in wanted), name


def test_a_constraint_of_one_install_does_not_hide_what_another_gets(monkeypatch):
    # The test extra can hold a package back that `pip install twine` gets at its newest: resolved as one set, only the
    # held version is in the key, and a new newest one changes nothing.
    newest = {"urllib3": "2.8.1"}

    def run(cmd, **kwargs):
        wanted = Path(cmd[3]).read_text(encoding="utf-8").split("\n")
        held = any(line.startswith("pytest-asyncio") for line in wanted)
        return SimpleNamespace(stdout="urllib3==%s\n" % ("1.26.0" if held else newest["urllib3"]))

    monkeypatch.setattr(ci_round.subprocess, "run", run)
    monkeypatch.setattr(ci_round, "downloaded_versions", lambda: ["geoip==1"])
    before = ci_round.key_of("tree", IMAGES, ci_round.resolve_today(ROOT))
    newest["urllib3"] = "2.8.2"
    assert ci_round.key_of("tree", IMAGES, ci_round.resolve_today(ROOT)) != before


# What each action of another repository that the round uses installs from the index, one tuple per command. Named with
# the commit: a new one is read again. The actions of GitHub (actions/...) install nothing from an index.
CORE_ACTIONS = "oss-invisible/core/.github/"
INSTALLS_OF_ACTIONS = {
    CORE_ACTIONS + "actions/workflow-rules@68e696f9eed0586ece128a4137f290d108068c79": [("pyyaml==6.0.3",)],
    # Installs only the wheels of a line, and a tree that names one has no key.
    CORE_ACTIONS + "actions/engine-candidate@50a384d6a2a5483c6f5cb897b8610b6870ff2ecf": [],
    CORE_ACTIONS + "actions/verdict@c128b214d458d7b5ae14dda348c841813d7ff202": [],
    CORE_ACTIONS + "actions/attest-verdict@cc9d169d47db3ac141c38ef2cc43647b9abb758d": [],
    # Runs its own script over the change and installs nothing.
    CORE_ACTIONS + "actions/published-names@5cc98c2f95914e4331f47ff13d0ac148c94ead1a": [],
    CORE_ACTIONS + "workflows/noreply-identity.yml@46815fde2e404c2c40e23403181e308727a850f4": [],
}
OTHER_INSTALLERS = re.compile(r"(?<![`\w-])(?:apt(?:-get)?(?: -\S+)* install|(?:brew|choco|winget|cargo|gem|dnf|zypper|conda) install"
                              r"|(?:yarn|pnpm) add|npx|npm exec)(?![\w-])")
# The programs of Python that install from an index are read the other way round: every command of a step that names one is
# an install this reader reads in full, or a form of the closed list below, which installs nothing. Anything else is refused.
PYTHON_INSTALLERS = re.compile(r"(?:(?<![\w-])(?:-[A-Za-z]*m|get-)?|(?<=:-))(?:pip[\d.]*|pipx|uvx|uv)(?![\w-])", re.I)
PIP_INSTALL = re.compile(r"(?<![`\w-])(?:uv )?pip3? install(?![\w-])")
# `uvx` has no such form, whatever follows it names a package to run, and `uv` itself has only the two below.
INSTALLS_NOTHING = re.compile(r"(?<![\w-])(?:(?:-mpip|pip3?|uv pip) (?:--version|freeze|list|check|cache|config)"
                              r"|uv (?:--version|cache))(?![\w-])")
# The two ways a job uses uv itself: the installer of astral, and a script run in the unpacked bundle, which resolves it.
UV_INSTALLER = "https://astral.sh/uv/install.sh"
UV_RUN = re.compile(r"uv run(?: --directory \S+)? python3? [^-\s]\S*")
PINNED_NPM = re.compile(r"(?:@[\w.-]+/)?[\w.-]+@\d+\.\d+\.\d+")
# The one install that names no version on its line: ci/npm-lock holds every package with its integrity, and is in the tree.
NPM_FROM_THE_LOCK = "npm ci --ignore-scripts --prefix ci/npm-lock"


def round_runs_and_uses():
    """([(workflow, script of a step)], [every `uses:`]) of ci.yml and of every workflow of this repository it calls."""
    names, runs, uses = ["ci.yml"], [], []
    steps = []
    for name in names:  # grows while it is read
        for job in yaml.safe_load((WORKFLOWS / name).read_text(encoding="utf-8"))["jobs"].values():
            called = job.get("uses", "")
            if called.startswith("./.github/workflows/"):
                names.append(called.rsplit("/", 1)[1])
            elif called:
                uses.append(called)
            steps += [(name, step) for step in job.get("steps", [])]
    for name, step in steps:  # grows while it is read: a local action is read like the workflow that calls it
        if "run" in step:
            runs.append((name, step["run"]))
        used = step.get("uses", "")
        if used.startswith("./.github/actions/"):
            action = yaml.safe_load((WORKFLOWS.parents[1] / used / "action.yml").read_text(encoding="utf-8"))
            steps += [(used, inner) for inner in action["runs"]["steps"]]
        elif used:
            uses.append(used)
    return runs, uses


def installs_of(script):
    """[(command, [the words of each set it needs] or None when it cannot be read)] of one script."""
    found = []
    for line in script.replace("\\\n", " ").split("\n"):
        if line.lstrip().startswith("#"):
            continue
        for part in re.split(r"\s#|;|&&|\|\|| \| |\s\d?>>?|(?<![>&])&(?![>&])", line):
            command = part.strip()
            pip = PIP_INSTALL.search(command)
            before = command[:pip.start()] if pip else command  # what follows an install is its arguments
            run = UV_RUN.match(command)
            if run and not PYTHON_INSTALLERS.search(command[run.end():]):
                found.append((command, [(".",), ("build-system",)]))
            elif PYTHON_INSTALLERS.search(INSTALLS_NOTHING.sub(" ", before).replace(UV_INSTALLER, " ")):
                found.append((command, None))
            elif pip:
                found.append((command, pip_sets(command[pip.end():])))
            elif re.search(r"(?<![`\w-])npm (?:i|ci|install)(?![\w-])", command):
                named = [w for w in shlex.split(command)[2:] if not w.startswith("-")]
                # Every package at an exact version: the tree says what is installed.
                pinned = bool(named) and all(PINNED_NPM.fullmatch(w) for w in named)
                found.append((command, [] if pinned or command == NPM_FROM_THE_LOCK else None))
            elif UV_INSTALLER in command:
                found.append((command, [("uv",)]))
            elif re.search(r"(?<![\w-])python3? -m build(?![\w-])", command):
                found.append((command, [("build-system",)]))
            elif OTHER_INSTALLERS.search(command):
                found.append((command, None))
    return found


def pip_sets(rest):
    """The sets of `pip install <rest>`: the command is one resolution, and an editable install also builds the tree."""
    words, editable = [], False
    for word in shlex.split(rest):
        built = re.fullmatch(r"(?:\$\(ls dist/\*\.whl\)|dist/\*\.whl)(\[[\w-]+\])?", word)
        if word == "-e":
            editable = True
        elif word in ("--upgrade", "--quiet", "-q"):
            continue
        elif word.startswith("-"):
            return None  # an option that changes what is installed
        else:
            words.append("." + (built.group(1) or "") if built else word)
    return [tuple(words)] + ([("build-system",)] if editable else [])


def unresolved(runs, uses):
    """(the faults, the sets the round needs)."""
    known = {frozenset(words) for words in getattr(ci_round, "INSTALLS", ())}
    faults, needed = [], set()
    listed = [(name, command, sets) for name, script in runs for command, sets in installs_of(script)]
    for used in uses:
        if used.startswith("actions/"):
            continue
        sets = INSTALLS_OF_ACTIONS.get(used)
        listed.append(("uses", used, sets))
    for name, command, sets in listed:
        if sets is None:
            faults.append("%s: %s: not an install the key can name" % (name, command))
            continue
        for words in sets:
            needed.add(frozenset(words))
            if frozenset(words) not in known:
                faults.append("%s: %s: no set of the key resolves %s" % (name, command, " ".join(words)))
    return faults, needed


def test_every_install_of_the_round_has_its_own_set_in_the_key():
    faults, needed = unresolved(*round_runs_and_uses())
    assert faults == []
    assert needed == {frozenset(words) for words in ci_round.INSTALLS}, "a set of the key that no command installs"


@pytest.mark.parametrize("script, fault", [
    ("pip install pyyaml", "resolves pyyaml"),
    ("python -m pip install --upgrade build twine", "resolves build twine"),
    ('pip install "$(ls dist/*.whl)[test]" twine', "resolves .[test] twine"),
    ("pip install -r requirements.txt", "not an install the key can name"),
    ("uv pip install --system ruff", "not an install the key can name"),
    ("sudo apt-get install -y jq", "not an install the key can name"),
    ("pipx install ruff", "not an install the key can name"),
    ("npm install -g @openai/codex@latest", "not an install the key can name"),
    ("npx -y prettier --check .", "not an install the key can name"),
    ("npx -y @anthropic-ai/mcpb validate .", "not an install the key can name"),
    ("npm exec --yes @anthropic-ai/mcpb validate .", "not an install the key can name"),
    ("npm ci", "not an install the key can name"),
    ("npm ci --prefix ci/npm-lock", "not an install the key can name"),
    ("npm install --ignore-scripts --prefix ci/npm-lock", "not an install the key can name"),
    ("uvx ruff check", "not an install the key can name"),
    ("pip --quiet install ruff", "not an install the key can name"),
    ("python -m pip -q install ruff", "not an install the key can name"),
    ("pip  install ruff", "not an install the key can name"),
    ("python -mpip install ruff", "not an install the key can name"),
    ("pip3.12 install ruff", "not an install the key can name"),
    ("uv pip sync requirements.txt", "not an install the key can name"),
    ("uv run --with ruff ruff check .", "not an install the key can name"),
    ("uv run --with ruff python x.py", "not an install the key can name"),
    ("uv run python -m pip install ruff", "not an install the key can name"),
    ("pip --version && uv --quiet pip install ruff", "not an install the key can name"),
    # These run a package from the index whatever the word after them says.
    ("uvx list", "not an install the key can name"),
    ("uvx check", "not an install the key can name"),
    ("uv check", "not an install the key can name"),
    # A module run with other flags in the same word, the bootstrap script, a name from a variable, and a name in capitals.
    ("python -mpipx run build", "not an install the key can name"),
    ("python -Impip install ruff", "not an install the key can name"),
    ("python get-pip.py ruff", "not an install the key can name"),
    ("curl https://bootstrap.pypa.io/get-pip.py | python", "not an install the key can name"),
    ("${PIP:-pip} install ruff", "not an install the key can name"),
    ("PIP install ruff", "not an install the key can name"),
    # A single & starts a second command; the one before it must not cover it.
    (f"{NPM_FROM_THE_LOCK} & apt-get install -y jq", "not an install the key can name"),
])
def test_an_install_without_its_set_is_caught(script, fault):
    runs, uses = round_runs_and_uses()
    faults, _ = unresolved(runs + [("ci.yml", "set -e\n" + script + "\n")], uses)
    assert len(faults) == 1 and fault in faults[0], faults


@pytest.mark.parametrize("script", ["pip --version", "python -m pip freeze", "pip list", "python -mpip check",
                                    "uv cache prune", "uv pip list", "pip config list"])
def test_a_form_that_installs_nothing_is_not_an_install(script):
    assert installs_of(script) == []


def test_each_side_of_a_single_ampersand_is_a_command_of_its_own():
    assert [command for command, _ in installs_of("pip install a & pip3 install b")] == ["pip install a", "pip3 install b"]


def test_the_steps_of_a_local_action_are_read():
    _, uses = round_runs_and_uses()
    assert any(used.startswith(CORE_ACTIONS + "actions/engine-candidate@") for used in uses), uses
    assert not any(used.startswith("./") for used in uses), uses


def test_an_action_at_a_commit_nobody_read_is_caught():
    runs, uses = round_runs_and_uses()
    faults, _ = unresolved(runs, uses + [CORE_ACTIONS + "actions/verdict@" + "0" * 40])
    assert len(faults) == 1 and "not an install the key can name" in faults[0], faults


def test_a_tree_that_names_a_line_has_no_key(repo):
    (repo / "ci").mkdir()
    (repo / "ci" / "engine-candidate.json").write_text("{}\n", encoding="utf-8")
    assert routed(repo, "pull_request", "refs/pull/1/merge") == {"mode": "full", "key": "", "run": ""}


def fake_index(monkeypatch, versions):
    """The two ways of asking the index what would be installed. A universal resolution lists every platform and every
    Python; a `pip install --dry-run` sees only the machine it runs on (the job `route`: Linux, one Python)."""
    markers = {"everywhere": "", "windows-only": "sys_platform == 'win32'", "old-python-only": "python_full_version < '3.12'"}

    def run(cmd, **kwargs):
        if cmd[0] == "uv":
            said = "".join("%s==%s%s\n" % (name, version, " ; " + markers[name] if markers[name] else "")
                           for name, version in sorted(versions.items()))
            return SimpleNamespace(stdout=said)
        here = [{"metadata": {"name": name, "version": version}} for name, version in versions.items() if not markers[name]]
        Path(cmd[cmd.index("--report") + 1]).write_text(json.dumps({"install": here}), encoding="utf-8")
        return SimpleNamespace(stdout="")

    monkeypatch.setattr(ci_round.subprocess, "run", run)
    monkeypatch.setattr(ci_round, "downloaded_versions", lambda: ["geoip==1"])


@pytest.mark.parametrize("moved", ["everywhere", "windows-only", "old-python-only"])
def test_a_new_version_for_any_machine_of_the_round_gives_a_new_key(monkeypatch, moved):
    versions = {"everywhere": "1.0", "windows-only": "310", "old-python-only": "2.0"}
    fake_index(monkeypatch, versions)
    before = ci_round.key_of("tree", IMAGES, ci_round.resolve_today(ROOT))
    fake_index(monkeypatch, dict(versions, **{moved: "999"}))
    assert ci_round.key_of("tree", IMAGES, ci_round.resolve_today(ROOT)) != before


def test_the_resolution_is_for_every_platform_from_the_lowest_python_of_the_package():
    asked = []

    def run(cmd, **kwargs):
        asked.append(cmd)
        return SimpleNamespace(stdout="# a comment==0\npywin32==311 ; sys_platform == 'win32'\n    # via mcp\n")

    assert ci_round.compile_with_uv(["mcp"], run) == ["pywin32==311 ; sys_platform == 'win32'"]
    lowest = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))["project"]["requires-python"]
    assert asked[0][:3] == ["uv", "pip", "compile"] and "--universal" in asked[0]
    assert lowest == ">=" + asked[0][asked[0].index("--python-version") + 1]
    with pytest.raises(ValueError):
        ci_round.compile_with_uv(["mcp"], lambda cmd, **kwargs: SimpleNamespace(stdout=""))


def test_the_route_job_installs_the_pinned_resolver():
    job = jobs_of((WORKFLOWS / "ci.yml").read_text(encoding="utf-8"))["route"]
    assert re.fullmatch(r"uv==\d+\.\d+\.\d+", ci_round.UV)
    assert job.index('python -m pip install --quiet "%s"' % ci_round.UV) < job.index("python scripts/ci_round.py")


def locked(root, packages):
    (root / "ci" / "npm-lock").mkdir(parents=True)
    (root / "ci" / "npm-lock" / "package-lock.json").write_text(json.dumps({"packages": packages}), encoding="utf-8")
    return root


def test_what_the_jobs_download_is_in_the_key(tmp_path):
    good = locked(tmp_path / "good", {"node_modules/@anthropic-ai/mcpb": {"version": "2.1.0"}})
    assert ci_round.downloaded_versions(lambda path: {"tag_name": "2026.12.01"}, good) == [
        "@anthropic-ai/mcpb==2.1.0", "geoip==2026.12.01"]
    for api, root in ((lambda path: {"tag_name": ""}, good),
                      (lambda path: {"tag_name": "1"}, locked(tmp_path / "empty", {})),
                      (lambda path: {"tag_name": "1"}, locked(tmp_path / "blank", {"node_modules/@anthropic-ai/mcpb": {"version": ""}}))):
        with pytest.raises(ValueError):
            ci_round.downloaded_versions(api, root)
    with pytest.raises(FileNotFoundError):
        ci_round.downloaded_versions(lambda path: {"tag_name": "1"}, tmp_path / "no-lock")


def test_a_green_run_of_a_pull_request_of_this_repository_proves():
    assert ci_round.prove(REPO, "k", api_of()) == 7
    assert ci_round.prove(REPO, "k", api_of(dict(RUN, event="merge_group"))) == 7


@pytest.mark.parametrize("api", [
    api_of(dict(RUN, conclusion="failure")),
    api_of(dict(RUN, conclusion=None)),
    api_of(dict(RUN, event="push")),
    api_of(dict(RUN, event="workflow_dispatch")),
    api_of(dict(RUN, path=".github/workflows/other.yml")),
    api_of(dict(RUN, head_repository={"full_name": "someone/playwright_mcp"})),
    api_of(expired=True),
    api_of(workflow_run={"id": 7, "repository_id": 1, "head_repository_id": 2}),
])
def test_nothing_else_proves(api):
    assert ci_round.prove(REPO, "k", api) is None


def git(root, *args):
    return subprocess.run(["git", "-C", str(root), *args], check=True, capture_output=True, text=True).stdout.strip()


@pytest.fixture
def repo(tmp_path):
    git(tmp_path, "init", "-q")
    (tmp_path / "a.txt").write_text("a\n", encoding="utf-8")
    git(tmp_path, "add", "a.txt")
    git(tmp_path, "-c", "user.name=t", "-c", "user.email=t@users.noreply.github.com", "commit", "-q", "-m", "one")
    return tmp_path


def routed(repo, event, ref, api=api_of(), **env):
    described = dict({"EVENT": event, "REF": ref, "REPO": REPO, "IMAGE_LINUX": "ubuntu-1", "IMAGE_WINDOWS": "windows-1"}, **env)
    return ci_round.route(described, repo, api, lambda root: ["pytest==9.0.0"])


def test_main_and_the_queue_reuse_a_proved_key(repo):
    for event, ref in (("push", "refs/heads/main"), ("merge_group", "refs/heads/gh-readonly-queue/main/x")):
        found = routed(repo, event, ref)
        assert (found["mode"], found["run"]) == ("reuse", "7")
        assert found["key"]


def test_a_pull_request_runs_and_leaves_its_key(repo):
    found = routed(repo, "pull_request", "refs/pull/1/merge")
    assert (found["mode"], found["run"]) == ("full", "")
    assert found["key"] == routed(repo, "push", "refs/heads/main")["key"]


def test_a_round_by_hand_and_a_line_never_reuse(repo):
    for event, ref in (("workflow_dispatch", "refs/heads/main"), ("push", "refs/heads/engine/firefox-79")):
        assert routed(repo, event, ref) == {"mode": "full", "key": "", "run": ""}


def test_a_doubt_runs_the_round(repo, tmp_path):
    def broken(path):
        raise OSError("no network")

    assert routed(repo, "push", "refs/heads/main", broken)["mode"] == "full"
    assert routed(tmp_path / "nowhere", "push", "refs/heads/main") == {"mode": "full", "key": "", "run": ""}
    assert routed(repo, "push", "refs/heads/main", IMAGE_WINDOWS="")["mode"] == "full"


def jobs_of(text):
    body = text.replace("\r\n", "\n").split("\njobs:\n", 1)[1]
    parts = re.split(r"(?m)^  ([A-Za-z0-9_-]+):\n", body)
    return dict(zip(parts[1::2], parts[2::2]))


def round_workflows():
    """The text of ci.yml and of every workflow of this repository it calls."""
    texts = [(WORKFLOWS / "ci.yml").read_text(encoding="utf-8")]
    called = re.findall(r"(?m)^    uses: \./\.github/workflows/(\S+)$", texts[0].replace("\r\n", "\n"))
    return texts + [(WORKFLOWS / name).read_text(encoding="utf-8") for name in called]


def labels_of(*texts):
    """The runner labels the jobs of these workflows ask for, one of a matrix read from its list."""
    found = set()
    for text in texts:
        for job in jobs_of(text).values():
            runs_on = re.search(r"(?m)^    runs-on: (.*)$", job)
            if not runs_on:
                continue  # a called workflow
            matrix = re.fullmatch(r"\$\{\{ matrix\.([\w-]+) \}\}", runs_on.group(1))
            if matrix:
                listed = re.search(r"(?m)^        %s: \[(.*)\]$" % matrix.group(1), job).group(1)
                found.update(label.strip().strip('"') for label in listed.split(","))
            else:
                found.add(runs_on.group(1).strip())
    return sorted(found)


def test_every_label_the_round_runs_on_is_in_the_key():
    texts = round_workflows()
    assert len(texts) > 1
    assert labels_of(*texts) == sorted(getattr(ci_round, "LABELS", {})), "a label whose image is not part of the key"
    for variable in ci_round.LABELS.values():
        assert variable in jobs_of(texts[0])["route"], variable


def test_a_label_the_round_gains_is_seen():
    gained = "name: x\njobs:\n  a:\n    strategy:\n      matrix:\n        os: [ubuntu-latest, ubuntu-24.04]\n    runs-on: ${{ matrix.os }}\n  b:\n    runs-on: windows-2025\n"
    assert labels_of(gained) == ["ubuntu-24.04", "ubuntu-latest", "windows-2025"]


@pytest.mark.parametrize("label", ROUND_LABELS)
def test_a_new_image_of_a_label_gives_a_new_key(repo, label):
    before = routed(repo, "pull_request", "refs/pull/1/merge")["key"]
    after = routed(repo, "pull_request", "refs/pull/1/merge", **{ci_round.LABELS[label]: "image-2"})["key"]
    assert before and after and before != after


@pytest.mark.parametrize("label", ROUND_LABELS)
def test_a_label_without_its_image_runs_the_round(repo, label):
    found = routed(repo, "push", "refs/heads/main", **{ci_round.LABELS[label]: ""})
    assert found == {"mode": "full", "key": "", "run": ""}


def test_the_round_of_a_pull_request_listens_to_every_base():
    # branch.yml runs nothing for a branch with an open pull request, whatever its base: right only while ci.yml runs a
    # pull request against every base.
    text = (WORKFLOWS / "ci.yml").read_text(encoding="utf-8").replace("\r\n", "\n")
    trigger = re.search(r"(?m)^  pull_request:[^\n]*\n((?:    .*\n)*)", text)
    assert trigger and not re.search(r"(?m)^    (branches|branches-ignore|paths|paths-ignore):", trigger.group(1))
