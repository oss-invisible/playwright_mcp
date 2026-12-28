"""publish.yml runs no package of the index that was not named by its hash. Its gate resolves and downloads what a user gets,
to read the seal of the core, and installs nothing beside the signed files; the dry run installs one tool from a lock. The one npm
package, which packs the bundles, comes from ci/npm-lock by its integrity. A script a step calls is a step too: every line
of scripts/ that names an installer is in a closed list."""

import ast
import json
import re
from pathlib import Path

import pytest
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


NPM_LOCK = ROOT / "ci" / "npm-lock"
NPM_PROGRAMS = re.compile(r"(?<![\w./-])(?:npm|npx|yarn|pnpm|corepack)(?![\w-])")
FROM_THE_LOCK = "if [ -f ci/npm-lock/package-lock.json ]; then npm ci --ignore-scripts --prefix ci/npm-lock; fi"


def npm_commands(text):
    lines = (line.strip() for line in text.replace("\\\n", " ").split("\n"))
    return [line.removeprefix("- ").removeprefix("run: ") for line in lines
            if not line.startswith("#") and NPM_PROGRAMS.search(line.split(" #", 1)[0])]


def test_the_publication_runs_no_npm_package_outside_the_lock():
    # One in the dry run and one in the job of the release page, each before it packs.
    assert npm_commands(PUBLISH.read_text(encoding="utf-8")) == [FROM_THE_LOCK, FROM_THE_LOCK]
    jobs = read_workflow(PUBLISH.read_text(encoding="utf-8"))["jobs"]
    for name, job in jobs.items():
        for step in job.get("steps", []):
            run = step.get("run", "")
            if "pack_bundle.py" in run:
                assert -1 < run.find(FROM_THE_LOCK) < run.find("pack_bundle.py"), name


def test_an_npm_command_added_to_the_publication_is_seen():
    for line in ("run: npx -y @anthropic-ai/mcpb pack .", "- run: npm install -g npm", "pnpm dlx x", "corepack enable"):
        assert npm_commands("    steps:\n      %s\n" % line) != [], line
    assert npm_commands("      # npm ci\n      - uses: actions/setup-node@abc\n") == []


def test_every_npm_package_of_the_lock_has_its_integrity():
    asked = json.loads((NPM_LOCK / "package.json").read_text(encoding="utf-8"))["dependencies"]
    packages = json.loads((NPM_LOCK / "package-lock.json").read_text(encoding="utf-8"))["packages"]
    assert packages[""]["dependencies"] == asked and list(asked) == ["@anthropic-ai/mcpb"]
    assert re.fullmatch(r"\d+\.\d+\.\d+", asked["@anthropic-ai/mcpb"])
    held = {name: package for name, package in packages.items() if name}
    assert "node_modules/@anthropic-ai/mcpb" in held
    assert [name for name, package in held.items()
            if not package.get("integrity", "").startswith("sha512-")
            or not package.get("resolved", "").startswith("https://registry.npmjs.org/")
            or package.get("hasInstallScript")] == []


def test_the_installed_packages_stay_out_of_what_is_built_and_a_new_lock_is_rehearsed():
    assert "node_modules/" in (ROOT / ".gitignore").read_text(encoding="utf-8").splitlines()
    dry = read_workflow((ROOT / ".github" / "workflows" / "publish-dry-run.yml").read_text(encoding="utf-8"))
    triggers = dry.get("on", dry.get(True))
    assert "ci/npm-lock/**" in triggers["pull_request"]["paths"]


SCRIPTS = ROOT / "scripts"
WORKFLOWS = ROOT / ".github" / "workflows"
NAMES_AN_INSTALLER = re.compile(
    r"(?<![\w-])(?:-[A-Za-z]*m|get-)?(?:pip[\d.]*|pipx|uvx|uv|npm|npx|yarn|pnpm|corepack)(?![\w-])"
    r"|(?<![`\w-])(?:apt(?:-get)?(?: -\S+)* install|(?:brew|choco|winget|cargo|gem|dnf|zypper|conda) install)(?![\w-])"
    # A download handed to a shell: it runs whatever the address answers today.
    r"|(?<![\w-])(?:curl|wget)(?![\w-])[\s\S]*?\|\s*(?:sudo(?: -\S+)* +)?(?:ba|z|da)?sh(?![\w-])"
    r"|(?<![\w-])(?:ba|z|da)?sh(?: -\S+)* +[\"']?[<$]\(\s*(?:curl|wget)(?![\w-])", re.I)
# What the scripts say about an installer today. None of these lines runs a package the tree does not name: `pip download` of
# ci_index_wait.py asks the index and installs nothing, `uv pip compile` of ci_round.py resolves names for the key of the
# round, and the rest is the names of those sets, text of messages and the lines check_content.py refuses in the documents.
IN_THE_SCRIPTS = {
    "check_content.py": [
        "%s: carries the uv installer but not the README's line `%s`",
        """(?:uvx[ \\t]+|[\\"'`])""",
        "astral.sh/uv/install",
        "docs/pip.md {}",
        "pip install pipx install pipx run",
    ],
    "ci_index_wait.py": [
        "::notice::pip resolves %s from the index, %d rounds in a row",
        "pip did not answer within %d s",
        "pip exited %d",
        "the index does not list %s to pip after %d s, %d of %d rounds in a row (%s): was it published?",
        "{} -m pip download --no-deps --no-cache-dir --disable-pip-version-check --quiet --index-url {} --dest {} {}",
    ],
    "ci_round.py": [
        "pip",
        "pip pytest",
        "uv",
        "uv pip compile named no package",
        "uv pip compile {} --universal --python-version {} --no-header --no-annotate",
        "uv==0.14.0",
    ],
    "pack_bundle.py": [
        "the packer of the lock is not installed: npm ci --ignore-scripts --prefix ci/npm-lock",
        "uv",
    ],
}


def names_of_pip(tree):
    """The names a script holds pip's own code under: pip run as a module of the script names no installer in any string."""
    held = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            held.update(a.asname or "pip" for a in node.names if a.name.split(".")[0] == "pip")
        elif isinstance(node, ast.ImportFrom) and (node.module or "").split(".")[0] == "pip":
            held.update(a.asname or a.name for a in node.names)
    return held


def words_of(node):
    return [w.value if isinstance(w, ast.Constant) and isinstance(w.value, str) else "{}" for w in node.elts]


def installer_lines(source):
    """Every string of a script that names an installer, docstrings and comments aside, and every call of pip's own code.
    A list, a tuple or an f-string is read as the one command line it is, a word that is not written out as ``{}``."""
    tree = ast.parse(source)
    prose = {id(node.value) for node in ast.walk(tree) if isinstance(node, ast.Expr)}
    found, taken = [], set()
    pip = names_of_pip(tree)
    for node in ast.walk(tree):  # a list is met before its words, an f-string before its parts
        if isinstance(node, ast.Call):
            root = node.func
            while isinstance(root, ast.Attribute):
                root = root.value
            if isinstance(root, ast.Name) and root.id in pip:
                asked = [words_of(a) if isinstance(a, (ast.List, ast.Tuple)) else ["{}"] for a in node.args]
                found.append(" ".join(["pip:", ast.unparse(node.func)] + [word for words in asked for word in words]))
        if isinstance(node, (ast.List, ast.Tuple, ast.JoinedStr)):
            parts = node.values if isinstance(node, ast.JoinedStr) else node.elts
            words = [w.value if isinstance(w, ast.Constant) and isinstance(w.value, str) else "{}" for w in parts]
            line = ("" if isinstance(node, ast.JoinedStr) else " ").join(words)
            if id(node) not in taken and NAMES_AN_INSTALLER.search(line):
                found.append(line)
                taken.update(id(w) for w in parts)
        elif isinstance(node, ast.Constant) and isinstance(node.value, str) and id(node) not in prose | taken:
            if NAMES_AN_INSTALLER.search(node.value):
                found.append(node.value)
    return sorted(found)


def scripts_the_steps_call():
    """The Python files the steps of the workflows of this repository run, as they are written."""
    called = set()
    for workflow in WORKFLOWS.glob("*.yml"):
        for job in read_workflow(workflow.read_text(encoding="utf-8"))["jobs"].values():
            for step in job.get("steps", []):
                called.update(re.findall(r"""python3?(?: -[IBu]+)* +"?([^\s"']+\.py)""", step.get("run", "")))
    return called


def read_scripts():
    held = {path.name: installer_lines(path.read_text(encoding="utf-8")) for path in sorted(SCRIPTS.glob("*.py"))}
    return {name: lines for name, lines in held.items() if lines}


def test_no_script_names_an_installer_nobody_read():
    assert read_scripts() == IN_THE_SCRIPTS


def test_every_script_a_step_calls_is_one_of_the_scripts_read():
    called = scripts_the_steps_call()
    assert any(path.endswith("scripts/pack_bundle.py") for path in called), "no step calls the packer: this test reads nothing"
    # The series' own reader of its open defects, fetched from the public repository by the step that runs it, and the judge of
    # the regression registry, which ci.yml checks out from the main of core. The publication runs only the first.
    outside = {path for path in called if not (SCRIPTS / Path(path).name).is_file()}
    assert outside == {"$S/tools/open_defects.py", "core-judge/scripts/ci_regressions.py"}
    assert "core-judge" not in PUBLISH.read_text(encoding="utf-8")


@pytest.mark.parametrize("source", [
    'npx = "npx.cmd" if win else "npx"\nsubprocess.run([npx, "-y", "@anthropic-ai/mcpb", "pack", a, b])\n',
    'subprocess.run(["npx", "-y", "@anthropic-ai/mcpb", "pack"])\n',
    'os.system("npx -y @anthropic-ai/mcpb pack .")\n',
    'subprocess.run("cd x && npm install -g y", shell=True)\n',
    'subprocess.run([sys.executable, "-m", "pip", "install", name])\n',
    'run(("uvx", tool))\n',
    'subprocess.run(f"pip install {name}", shell=True)\n',
])
def test_a_script_that_runs_a_package_of_the_index_is_seen(source):
    assert installer_lines(source) != [], source


def test_the_words_of_a_script_about_itself_are_not_read():
    assert installer_lines('''"""npx -y x"""\n# pip install x\ndef f():\n    "uvx x"\n    return "ci/npm-lock"\n''') == []


def test_a_verb_changed_in_a_list_is_seen():
    asked = installer_lines('subprocess.run([sys.executable, "-m", "pip", "download", name])\n')
    assert asked == ["{} -m pip download {}"]
    assert installer_lines('subprocess.run([sys.executable, "-m", "pip", "install", name])\n') != asked


@pytest.mark.parametrize("source", [
    'subprocess.run("curl -LsSf https://example.org/install.sh | sh", shell=True)\n',
    'subprocess.run(["bash", "-c", "wget -qO- https://example.org/x | sudo bash"])\n',
    'os.system(f"curl -fsSL {url} | sh -s -- -y")\n',
    'os.system("sh -c \\"$(curl -fsSL https://example.org)\\"")\n',
    'os.system(f"bash <(wget -qO- {url})")\n',
    'import pip\npip.main(["install", name])\n',
    'import pip._internal\npip._internal.main(["install", name])\n',
    'from pip._internal.cli.main import main as run\nrun(["install", name])\n',
    'import pip as installer\ninstaller.main(args)\n',
])
def test_a_download_run_by_a_shell_and_pip_called_as_a_module_are_seen(source):
    assert installer_lines(source) != [], source


@pytest.mark.parametrize("source", [
    'subprocess.run(["curl", "-sSf", url, "-o", out])\n',
    'subprocess.run("curl -s https://example.org/f | sha256sum", shell=True)\n',
    'import argparse\nargparse.main(["install"])\n',
])
def test_a_download_that_no_shell_runs_is_not_an_installer(source):
    assert installer_lines(source) == [], source
