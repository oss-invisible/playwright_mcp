"""A release is cut by a workflow: what `scripts/release_line.py` decides and what it refuses."""
from __future__ import annotations

import importlib.util
import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
_spec = importlib.util.spec_from_file_location("release_line", ROOT / "scripts" / "release_line.py")
rl = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(rl)

ASKS = dict(sha="a" * 40, version="77.77.0", on_index=False, tag_commit=None, tag_is_ancestor=False)


def test_a_number_the_index_does_not_serve_is_asked():
    assert rl.decide(**ASKS)[0] is True
    assert rl.decide(**{**ASKS, "tag_commit": "a" * 40})[0] is True


@pytest.mark.parametrize("changed", [
    {"on_index": True},
    {"tag_commit": "b" * 40, "tag_is_ancestor": True},
])
def test_a_commit_that_asks_for_nothing_publishes_nothing(changed):
    assert rl.decide(**{**ASKS, **changed})[0] is False


def test_a_tag_outside_the_line_is_refused():
    with pytest.raises(rl.Refused):
        rl.decide(**{**ASKS, "tag_commit": "b" * 40})


def _run(path, conclusion="success", status="completed", event="push", at="2026-12-23T10:00:00Z", number=1):
    return dict(path=path, conclusion=conclusion, status=status, event=event, created_at=at, id=number)


# The repository has one round; the function is judged on two, so a second one cannot be added without it.
TESTS, GATES = rl.ROUNDS[0], ".github/workflows/second.yml"
BOTH = (TESTS, GATES)


def test_every_round_green_is_ready():
    assert rl.rounds_are_green([_run(TESTS), _run(GATES)], BOTH)[0] is True
    again = _run(GATES, at="2026-12-23T11:00:00Z", number=2)
    assert rl.rounds_are_green([_run(TESTS), _run(GATES, "failure"), again], BOTH)[0] is True
    assert rl.rounds_are_green([_run(TESTS)])[0] is True
    assert rl.rounds_are_green([_run(TESTS, "failure")])[0] is False


@pytest.mark.parametrize("last", [
    _run(GATES, "failure"),
    _run(GATES, "cancelled"),
    _run(GATES, None, status="in_progress"),
])
def test_a_round_that_is_not_green_publishes_nothing(last):
    assert rl.rounds_are_green([_run(TESTS), last], BOTH)[0] is False


@pytest.mark.parametrize("runs", [[_run(TESTS)], [_run(TESTS), _run(GATES, event="pull_request")], []])
def test_a_round_that_did_not_run_is_refused(runs):
    with pytest.raises(rl.Refused):
        rl.rounds_are_green(runs, BOTH)


def test_the_rounds_are_the_workflows_that_start_the_tag():
    head = (ROOT / ".github" / "workflows" / "release-line.yml").read_text(encoding="utf-8")
    names = [re.search(r"(?m)^name: (\S+)", (ROOT / path).read_text(encoding="utf-8")).group(1) for path in rl.ROUNDS]
    assert f"    workflows: [{', '.join(names)}]\n" in head.replace("\r\n", "\n")


def _job(name, job):
    """The lines of one job of a workflow, without comments (PyYAML is not a dependency of this package)."""
    text = (ROOT / ".github" / "workflows" / name).read_text(encoding="utf-8").replace("\r\n", "\n")
    block = text.split(f"\n  {job}:\n", 1)[1]
    lines = []
    for line in block.split("\n"):
        if re.match(r"  \S", line):
            break
        if not line.lstrip().startswith("#"):
            lines.append(line)
    return "\n".join(lines) + "\n"


def _steps(body):
    """{name: its lines} of the steps of a job that have a name."""
    steps = body.split("\n    steps:\n", 1)[1]
    out = {}
    for step in re.split(r"(?m)^      - ", steps):
        if step.startswith("name: "):
            out[step.split("\n", 1)[0][len("name: "):]] = step
    return out


def test_the_tag_job_runs_only_for_a_green_run_of_this_repository_and_starts_publish():
    job = _job("release-line.yml", "tag")
    head = job.split("\n    steps:\n", 1)[0]
    assert "github.event.workflow_run.conclusion == 'success'" in head
    assert "github.event.workflow_run.event != 'pull_request'" in head
    assert "github.event.workflow_run.head_repository.full_name == github.repository" in head
    assert "release_line.py decide" in job and 'gh workflow run publish.yml --ref "$TAG"' in job


def test_publish_judges_a_tag_started_by_hand_like_a_pushed_one():
    gate = _job("publish.yml", "gate")
    step = _steps(gate)["the tag names the version being built"]
    # No condition on the step, and a ref that is not a version tag is refused.
    assert not re.search(r"(?m)^\s+if:", step)
    assert 'if [[ "$GITHUB_REF" != refs/tags/v* ]]; then' in step
    assert not re.search(r"(?m)^\s+if:.*event_name == 'push'", gate)


def test_a_list_of_runs_read_only_in_part_cuts_no_tag(monkeypatch):
    monkeypatch.setenv("GITHUB_REPOSITORY", "owner/repo")
    monkeypatch.setattr(rl, "pyproject_field", {"name": "p", "version": "77.77.0"}.get)
    monkeypatch.setattr(rl, "git", lambda *a: "")
    monkeypatch.setattr(rl, "is_on_index", lambda *a: False)
    monkeypatch.setattr(rl, "gh", lambda *a: '{"total_count": 101, "workflow_runs": []}')
    with pytest.raises(rl.Refused, match="101 runs"):
        rl.cmd_decide(type("A", (), {"sha": "a" * 40})())
