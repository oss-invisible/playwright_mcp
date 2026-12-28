"""scripts/ci_round.py: a round is reused only on the proof of a green run of a pull request or of the queue with the same key."""
from __future__ import annotations

import importlib.util
import json
import re
import subprocess
import tomllib
from pathlib import Path
from types import SimpleNamespace

import pytest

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
    wanted = ci_round.requirements((ROOT / "pyproject.toml").read_text(encoding="utf-8"))
    assert any(r.startswith("invisible-core>=") for r in wanted)
    for name in ("invisible-playwright", "pytest", "hatchling", "ruff", "build", "twine", "uv", "pip"):
        assert any(r.startswith(name) for r in wanted), name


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


def test_what_the_jobs_download_is_in_the_key():
    said = lambda cmd, **kwargs: SimpleNamespace(stdout="2.1.0\n")
    assert ci_round.downloaded_versions(lambda path: {"tag_name": "2026.12.01"}, said) == [
        "@anthropic-ai/mcpb==2.1.0", "geoip==2026.12.01"]
    for api, run in ((lambda path: {"tag_name": ""}, said),
                     (lambda path: {"tag_name": "1"}, lambda cmd, **kwargs: SimpleNamespace(stdout=""))):
        with pytest.raises(ValueError):
            ci_round.downloaded_versions(api, run)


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
