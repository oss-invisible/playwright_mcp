"""The route of a round of ci.yml: the key of what would be judged, and whether a green run already judged it.

The key is one hash of everything that decides a verdict: the tree (the workflows and the pinned actions that judge are in
it), the runner images, and the versions served today for everything the jobs install or download. Every install command of
the round is resolved on its own, for every platform from the lowest Python of the package (`uv pip compile --universal`),
so a dependency that only Windows or only one Python installs is in the key. A part that is unknown gives no key, and so
does a tree that names a line of the engine (ci/engine-candidate.json): its jobs install wheels the key cannot read. One
declared limit: GitHub can roll out two builds of the same image within a round, and the key reads one of them.

The gate of a green pull request run, or of a merge queue run, uploads the artifact `round-key-<key>`. A push of main and a
queue entry look for it, and only a run of .github/workflows/ci.yml of this repository (never of a fork), of a pull request
or of the queue, concluded with success, proves anything. Then the mode is `reuse` and only what reads something outside the
tree runs again. A round started by hand, a round of a line of the engine and anything that cannot be computed or asked is
`full`: the answer to a doubt is to run.

    python scripts/ci_round.py      writes mode, key and run to GITHUB_OUTPUT
"""
import hashlib
import json
import os
import subprocess
import sys
import tempfile
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ARTIFACT = "round-key-"
WORKFLOW = ".github/workflows/ci.yml"
PROVING_EVENTS = ("pull_request", "merge_group")
# The runner labels of the jobs of a round (ci.yml and short.yml), and the variable that carries the image of each one.
LABELS = {"ubuntu-latest": "IMAGE_LINUX", "windows-latest": "IMAGE_WINDOWS"}
# The tool that resolves the packages (the step of the job `route` installs this version).
UV = "uv==0.14.0"
# One set for every way a job of the round installs from the index, worded as the command words it. Each set is resolved on
# its own: resolved together, a constraint of one (the test extra) holds a package back and the key misses the version
# another command gets (`pip install twine`). tests/test_ci_round.py reads the workflows and refuses a command with no set.
INSTALLS = (
    (UV,),
    ("pip",),
    ("pip", "pytest"),
    (".[test]",),
    (".[test]", "ruff>=0.6"),
    (".",),                # the built wheel in a clean environment, and `uv run` of the unpacked bundle
    ("build",),
    ("twine",),
    ("uv",),               # the installer of astral takes the newest
    ("pyyaml==6.0.3",),    # the workflow-rules action
    ("cryptography>=42",), # the laboratory key a browser of a round starts with
    ("build-system",),     # the isolated environment that builds the tree: `python -m build`, an editable install, `uv run`
)
# What hatchling asks for on top of the build requirements of pyproject.toml, for an editable install.
EDITABLE = "editables~=0.3"
# The pointer of an engine line: the wheels it names are installed, and their dependencies are not those of this tree.
POINTER = "ci/engine-candidate.json"
# The lowest Python of the package: a universal resolution then covers every platform and every later Python.
PYTHON = "3.11"
# Downloaded by the jobs outside the index: the bundle CLI, at the version of its npm lock, and the GeoIP database the engine
# reads, at whatever version is current.
MCPB = "@anthropic-ai/mcpb"
NPM_LOCK = "ci/npm-lock/package-lock.json"
GEOIP_RELEASE = "repos/daijro/geoip-all-in-one/releases/latest"


def _git(root, *args):
    return subprocess.run(["git", "-C", str(root), *args], check=True, capture_output=True, text=True, encoding="utf-8").stdout.strip()


def requirement_sets(pyproject_text):
    """{the words of the command: what it asks the index for}, one for every set of INSTALLS."""
    data = tomllib.loads(pyproject_text)
    project = data["project"]
    of_tree = {".": project.get("dependencies", [])}
    of_tree[".[test]"] = [*of_tree["."], *project.get("optional-dependencies", {}).get("test", [])]
    of_tree["build-system"] = [*data.get("build-system", {}).get("requires", []), EDITABLE]
    return {" ".join(words): [requirement for word in words for requirement in of_tree.get(word, [word])] for words in INSTALLS}


def compile_with_uv(reqs, run=subprocess.run):
    """`name==version ; marker` for every platform and Python the round can run on."""
    with tempfile.TemporaryDirectory() as folder:
        source = Path(folder) / "requirements.in"
        source.write_text("\n".join(reqs) + "\n", encoding="utf-8")
        done = run(["uv", "pip", "compile", str(source), "--universal", "--python-version", PYTHON, "--no-header", "--no-annotate"],
                   capture_output=True, text=True, check=True, timeout=300)
    lines = [line.strip() for line in done.stdout.splitlines() if "==" in line and not line.lstrip().startswith("#")]
    if not lines:
        raise ValueError("uv pip compile named no package")
    return lines


def gh_api(path):
    done = subprocess.run(["gh", "api", path], check=True, capture_output=True, text=True, encoding="utf-8", timeout=60)
    return json.loads(done.stdout)


def downloaded_versions(api=gh_api, root=ROOT):
    """The versions of what the jobs download outside the index. A missing or empty one raises."""
    packages = json.loads((root / NPM_LOCK).read_text(encoding="utf-8"))["packages"]
    mcpb = packages.get("node_modules/" + MCPB, {}).get("version", "")
    geoip = api(GEOIP_RELEASE)["tag_name"]
    if not mcpb or not geoip:
        raise ValueError("no version for %s" % (MCPB if not mcpb else "the GeoIP database"))
    return ["%s==%s" % (MCPB, mcpb), "geoip==%s" % geoip]


def resolve_today(root=ROOT):
    sets = requirement_sets((root / "pyproject.toml").read_text(encoding="utf-8"))
    versions = ["%s: %s" % (name, line) for name, wanted in sets.items() for line in compile_with_uv(wanted, subprocess.run)]
    versions += downloaded_versions()
    print("in the key:\n" + "\n".join(versions))
    return versions


def key_of(tree, images, versions):
    """One hash over everything that decides a verdict. A part that is unknown gives no key ("")."""
    if not tree or not images or not all(images.values()) or not versions:
        return ""
    parts = {"tree": tree, "images": images, "versions": versions}
    return hashlib.sha256(json.dumps(parts, sort_keys=True).encode("utf-8")).hexdigest()


def prove(repo, key, api=gh_api):
    """The id of a green run of a pull request or of the queue that judged `key`, or None."""
    listed = api("repos/%s/actions/artifacts?name=%s%s&per_page=30" % (repo, ARTIFACT, key))
    for artifact in listed.get("artifacts", []):
        origin = artifact.get("workflow_run") or {}
        if artifact.get("expired") or not origin.get("id") or origin.get("head_repository_id") != origin.get("repository_id"):
            continue
        run = api("repos/%s/actions/runs/%d" % (repo, origin["id"]))
        if (str(run.get("path", "")).split("@")[0] == WORKFLOW and run.get("event") in PROVING_EVENTS
                and run.get("conclusion") == "success" and (run.get("head_repository") or {}).get("full_name") == repo):
            return run["id"]
    return None


def always_full(event, ref):
    """The rounds that neither leave a key nor reuse one."""
    return event == "workflow_dispatch" or ref.startswith("refs/heads/engine/")


def may_reuse(event, ref):
    return event == "merge_group" or (event == "push" and ref == "refs/heads/main")


def route(env, root=ROOT, api=gh_api, resolve=resolve_today):
    """-> {mode, key, run} of the round described by the environment of the job."""
    event, ref = env["EVENT"], env["REF"]
    found = {"mode": "full", "key": "", "run": ""}
    if always_full(event, ref) or (Path(root) / POINTER).exists():
        return found
    try:
        images = {label: env.get(variable, "") for label, variable in LABELS.items()}
        found["key"] = key_of(_git(root, "rev-parse", "HEAD^{tree}"), images, resolve(root))
        proof = prove(env["REPO"], found["key"], api) if found["key"] and may_reuse(event, ref) else None
    except (subprocess.SubprocessError, OSError, ValueError, KeyError) as exc:
        print("the key or its proof could not be computed, so the round runs: %s: %s" % (type(exc).__name__, exc))
        return found
    if proof:
        found.update(mode="reuse", run=str(proof))
    return found


def main():
    found = route(os.environ)
    lines = "".join("%s=%s\n" % item for item in found.items())
    sys.stdout.write(lines)
    if os.environ.get("GITHUB_OUTPUT"):
        with open(os.environ["GITHUB_OUTPUT"], "a", encoding="utf-8") as fh:
            fh.write(lines)
    if os.environ.get("GITHUB_STEP_SUMMARY"):
        said = ("reused: the verdict of run %s, which judged the same key" % found["run"]) if found["mode"] == "reuse" else (
            "executed: the whole round")
        with open(os.environ["GITHUB_STEP_SUMMARY"], "a", encoding="utf-8") as fh:
            fh.write("%s\n\nkey `%s`\n" % (said, found["key"] or "none"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
