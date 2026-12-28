"""Publishing is a promotion: publish.yml uploads the files an engine line proved and signed, and builds nothing."""
import subprocess
import shutil
import os
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def _job(name, job):
    """The lines of one job of a workflow, without comments (PyYAML is not a dependency of this package)."""
    text = (ROOT / ".github" / "workflows" / name).read_text(encoding="utf-8").replace("\r\n", "\n")
    lines = []
    for line in text.split(f"\n  {job}:\n", 1)[1].split("\n"):
        if re.match(r"  \S", line):
            break
        if not line.lstrip().startswith("#"):
            lines.append(line)
    return "\n".join(lines) + "\n"


def _text(name):
    return (ROOT / ".github" / "workflows" / name).read_text(encoding="utf-8").replace("\r\n", "\n")


def test_publish_uploads_the_proved_files_and_builds_nothing():
    text, gate, upload = _text("publish.yml"), _job("publish.yml", "gate"), _job("publish.yml", "upload")
    trigger = text.split("\non:\n", 1)[1].split("\npermissions:", 1)[0]
    assert 'branches: ["release/**"]' in trigger and "tags:" not in trigger
    assert "python -m build" not in text
    for asked in ("actions/verify-verdict@", "workflow: .github/workflows/ci.yml", "refs: refs/heads/engine/firefox-*",
                  "open_defects.py", "does not serve the archive", "does not start with the number"):
        assert asked in gate, asked
    assert "    needs: [already-published, gate]\n" in upload
    assert "name: package-dist" in upload and "run-id: ${{ needs.gate.outputs.run }}" in upload
    # the tag is cut after the upload, in its own last job, on the commit that was published; a refused tag leaves
    # the upload done, and that job is redone alone
    assert "refs/tags" not in upload and "gh release" not in upload
    after = _job("publish.yml", "release_page")
    assert "    needs: [already-published, on-index]\n" in after
    # the commit is the one whose tree built the very wheel the index serves; a tag already elsewhere is red
    assert after.index("digests.sha256") < after.index('rev-parse "$SHA^{tree}"') < after.index('-f "ref=refs/tags/$TAG"') < after.index("gh release create")
    assert '[ "$AT" = "$SHA" ] && exit 0' in after
    assert text.count('-f "ref=refs/tags/$TAG"') == 1 and "gh-action-pypi-publish" not in after


def test_publishing_starts_only_from_a_release_branch_or_by_hand_like_the_other_two_clients():
    """The selenium and puppeteer adapters publish from `release/**` or by hand, one at a time: a release is an act somebody took.

    A publish.yml that also started on a push to main was red there for as long as main declared a version nobody had proved.
    `workflow_call` is the dry run, which uploads nothing."""
    text = _text("publish.yml")
    trigger = text.split("\non:\n", 1)[1].split("\npermissions:", 1)[0]
    assert set(re.findall(r"(?m)^  (\w+):", trigger)) == {"push", "workflow_dispatch", "workflow_call"}
    push = re.search(r"(?m)^  push:\n((?:    .*\n)+)", trigger + "\n").group(1)
    assert push.split() == ["branches:", '["release/**"]']
    group = re.search(r"(?m)^concurrency:\n  group: (.+)$", text).group(1)
    assert group.endswith("|| 'publish' }}"), group


def test_the_tag_job_demands_a_green_gate_of_the_run_that_built_the_wheel():
    job = (ROOT / ".github/workflows/publish.yml").read_text(encoding="utf-8").split("\n  release_page:\n", 1)[1]
    assert job.index('select(.name == "gate")') < job.index('[ "$GATE" = success ]') < job.index('-f "ref=refs/tags/$TAG"')


def test_a_push_to_an_engine_line_runs_the_round_and_signs_it():
    trigger = _text("ci.yml").split("\n  push:\n", 1)[1].split("\n  pull_request:", 1)[0]
    assert '"engine/firefox-*"' in trigger
    gate = _job("ci.yml", "gate")
    assert "actions/attest-verdict@" in gate and "name: package-dist" in gate
    assert gate.index("actions/verdict@") < gate.index("actions/attest-verdict@")


def test_the_release_page_is_published_only_once_it_is_filled():
    page = _job("publish.yml", "release_page")
    assert page.index('gh release create "$TAG" --draft') < page.index("gh release upload") < page.index("--draft=false")


def test_the_line_takes_built_files_on_their_build_signature_and_publish_compares_the_index():
    start = (ROOT / ".github/workflows/ci.yml").read_text(encoding="utf-8")
    assert "--signer-workflow oss-invisible/core/.github/workflows/ci.yml" in start and '--source-digest "$SHA"' in start
    assert "verify-verdict@" not in start.split("\n  gate:\n")[0]
    assert "--signer-workflow oss-invisible/playwright/.github/workflows/tests.yml" in start
    gate = (ROOT / ".github/workflows/publish.yml").read_text(encoding="utf-8")
    assert gate.index("what the line ran on is what the index serves") < gate.index("\n  upload:\n")
    assert "for PAIR in core_run:core:invisible-core wrapper_run:playwright:invisible-playwright; do" in gate


def test_the_defect_list_is_read_from_the_code_repository_with_the_read_key_and_never_printed():
    """The list lives in the private repository of the engine's code; the log of this workflow is public."""
    gate = _job("publish.yml", "gate")
    step = gate[gate.index("- name: no known defect is open"):gate.index("- name: the number is the engine's")]
    assert gate.index("- id: engine-read\n") < gate.index("- name: no known defect is open")
    for asked in ("client-id: ${{ vars.ENGINE_READ_CLIENT_ID }}", "private-key: ${{ secrets.ENGINE_READ_APP_KEY }}",
                  "repositories: engine\n", "permission-contents: read\n"):
        assert asked in gate, asked
    assert "GH_TOKEN: ${{ steps.engine-read.outputs.token }}" in step
    assert '"repos/oss-invisible/engine/contents/$f?ref=main"' in step
    assert "firefox_antidetect_patch" not in step
    judge = [line for line in step.splitlines() if 'python "$S/tools/open_defects.py"' in line]
    assert len(judge) == 1 and judge[0].strip().startswith("if ! ") and judge[0].endswith('> "$S/verdict.log" 2>&1; then')
    assert "cat " not in step


def test_the_open_defects_step_takes_every_file_the_series_tool_reads():
    step = _job("publish.yml", "gate")
    for f in ("tools/open-defects.json", "tools/regressions.json", "tools/open_defects.py", "tools/failure.py",
              "docs/decisions/ci-14-the-regression-registry-and-the-known-defects.md"):
        assert f in step
    assert 'python "$S/tools/open_defects.py"' in step
    call = step[step.index("- name: no known defect is open"):step.index("- name: the number is the engine's")]
    assert "VERSION: ${{ needs.already-published.outputs.version }}" in call
    assert '--kind release --release "${VERSION%%.*}"' in call


def test_the_tag_finds_the_released_commit_under_the_commits_of_the_register(tmp_path):
    """A hand run after the upload starts on a branch that moved: the walk of the workflow itself, on such a branch."""
    job = _job("publish.yml", "release_page")
    walk = job[job.index("for SHA in $(git rev-list --first-parent"):]
    walk = walk[:walk.index("exit 1", walk.index("no commit of this branch")) + len("exit 1")]

    def run(*args):
        return subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@example.invalid", "-c", "core.autocrlf=false", *args],
                              cwd=tmp_path, check=True, capture_output=True, text=True).stdout.strip()

    def commit(name, subject):
        (tmp_path / name).write_text(subject, encoding="utf-8")
        run("add", name)
        run("commit", "-q", "-m", subject)
        return run("rev-parse", "HEAD")

    run("init", "-q")
    released = commit("package.txt", "the release")
    tree = run("rev-parse", "HEAD^{tree}")
    commit("ledger.json", "record 79.14.0 as published")
    commit("set.json", "ci: the published set after 79.14.0")

    git = Path(shutil.which("git")).resolve()
    # on Windows the `bash` of PATH can be WSL's: take the one that comes with git
    bash = next((str(p / "bin" / "bash.exe") for p in git.parents if (p / "bin" / "bash.exe").is_file()), "bash")
    out = tmp_path / "out.txt"
    env = dict(os.environ, TREE=tree, GITHUB_OUTPUT=out.as_posix(), VERSION="79.14.0")
    subprocess.run([bash, "-c", "set -euo pipefail\n" + walk], cwd=tmp_path, env=env, check=True)
    assert out.read_text(encoding="utf-8").strip() == "sha=" + released
