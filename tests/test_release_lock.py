"""publish.yml runs no package of the index that was not named by its hash. Its gate resolves and downloads what a user gets,
to read the seal of the core, and installs nothing beside the signed files; the dry run installs one tool from a lock."""

import re
from pathlib import Path

from test_the_dry_run_walks_the_whole_road import read_workflow

ROOT = Path(__file__).resolve().parents[1]
PUBLISH = ROOT / ".github" / "workflows" / "publish.yml"
LOCK = ROOT / "ci" / "py-lock" / "release.txt"
INSTALLERS = re.compile(r"(?<![\w.-])(?:-mpip|pip[\d.]*|pipx|uvx|uv)(?![\w-])")


def commands(text):
    """The lines of publish.yml that name an installer of Python, comments aside."""
    lines = (line.strip() for line in text.replace("\\\n", " ").split("\n"))
    return [line.removeprefix("- ").removeprefix("run: ") for line in lines
            if not line.startswith("#") and INSTALLERS.search(line.split(" #", 1)[0])]


def test_the_publication_installs_nothing_the_index_can_change():
    assert commands(PUBLISH.read_text(encoding="utf-8")) == [
        # Resolves and downloads; neither installs nor runs a package.
        'python -m pip install --dry-run --ignore-installed --only-binary=:all: --report "$RUNNER_TEMP/resolved.json"'
        ' -r "$RUNNER_TEMP/wanted.txt"',
        'python -m pip download --no-deps --only-binary=:all: -d "$RUNNER_TEMP/core" "invisible-core==$CORE"',
        # The dry run, which cannot publish.
        "python -m pip install --quiet --require-hashes --only-binary=:all: -r road/ci/py-lock/release.txt",
    ]


def test_a_command_added_to_the_publication_is_seen():
    for line in ("run: pip install twine", "- run: python -m pip install --upgrade pip", "uvx twine upload dist/*"):
        assert commands("    steps:\n      %s\n" % line) != [], line
    assert commands("      # pip install twine\n      - uses: pypa/gh-action-pypi-publish@abc\n") == []


def fetched_after_the_files_arrived(runs):
    """The scripts of a job that bring in or unpack something else once ``gh run download`` has put the files of another run there."""
    arrived = next((i for i, run in enumerate(runs) if "gh run download" in run), len(runs))
    return [run for run in runs[arrived:] if re.search(r"(?<![\w.-])(?:unzip|tar|pip[\d.]*)\s", run)]


def test_nothing_is_fetched_or_unpacked_after_the_signed_files_have_arrived():
    jobs = read_workflow(PUBLISH.read_text(encoding="utf-8"))["jobs"]
    held = {name: [step.get("run", "") for step in job.get("steps", [])] for name, job in jobs.items()}
    assert any("gh run download" in run for run in held["gate"]), "the gate no longer takes the files of the line: this test reads nothing"
    assert {name: fetched_after_the_files_arrived(runs) for name, runs in held.items()} == dict.fromkeys(held, [])


def test_a_fetch_after_the_signed_files_is_seen():
    files = 'gh run download "$ID" -n package-dist -D dist'
    for later in ("python -m pip download x", 'unzip -p "$W"/a.whl b > c', 'tar xzf a.tar.gz b'):
        assert fetched_after_the_files_arrived([files, later]) == [later]
        assert fetched_after_the_files_arrived([later, files]) == []
    assert fetched_after_the_files_arrived([files, 'ls dist/*.tar.gz']) == []


def test_every_entry_of_the_lock_has_its_hash():
    entries, current = [], None
    for line in LOCK.read_text(encoding="utf-8").splitlines():
        if line and not line.startswith((" ", "#")):
            current = [line]
            entries.append(current)
        elif line.strip().startswith("--hash=sha256:") and current:
            current.append(line.strip())
    assert [entry[0].split("==")[0] for entry in entries] == ["trove-classifiers"]
    assert all(len(entry) > 1 for entry in entries), entries
