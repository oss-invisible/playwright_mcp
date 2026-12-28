"""The workflow job that drives a real engine passes the laboratory secret, and no other job does.

A browser of this version starts only with a key. The rule is ``invisible_core.testing.workflows``; the lists are of the
jobs of this repository.
"""
from __future__ import annotations

import pathlib
import re

from invisible_core.testing import workflows

ROOT = pathlib.Path(__file__).resolve().parents[1]
OPENS = {"ci.yml": ["e2e", "regressions-prove"]}
#: The jobs whose text reads like a start and open no command channel: the key is not theirs.
CLOSED = {
    "short.yml": {"short": "reads the text of the tree and runs the changed tests with the e2e ones deselected: no engine"},
    "ci.yml": {
        "test": "`-m 'not ui and not e2e'`: no engine",
        "build": "builds the package and imports it: no engine",
        "bundle": "packs the bundle and asks it for its tool list: no engine",
        "gate": "the verdict of the other jobs: no engine",
    },
}

#: The one step that sees the secret: it makes the key and does nothing else. What installs, fetches or drives a browser
#: runs without it and finds the key in ``INVISIBLE_TRACKING_DIR``.
KEY_MAKER = [
    "env:",
    "TRACKING_LAB_KEY: ${{ secrets.TRACKING_LAB_KEY }}",
    'run: python -m invisible_core.testing.tracking "$RUNNER_TEMP/tracking-key" >> "$GITHUB_ENV"',
]


def test_every_job_that_opens_the_engine_passes_the_key_and_no_other():
    assert workflows.problems(ROOT / ".github" / "workflows", opens=OPENS, closed=CLOSED) == []


def also_seen(folder):
    """The workflows of ``folder`` where something besides the key maker can read the laboratory secret."""
    out = []
    for path in sorted(folder.glob("*.y*ml")):
        lines = [line for line in path.read_text(encoding="utf-8").splitlines() if not line.lstrip().startswith("#")]
        text = "\n".join(lines)
        accepted = 0
        for job, body in workflows.jobs(text).items():
            head, *steps = re.split(r"(?m)^(?=      - )", "\n".join(body) + "\n")
            if not steps:  # a call of another workflow: ``workflows.problems`` reads what it passes
                accepted += head.count("secrets.TRACKING_LAB_KEY")
            for step in steps:
                written = [line.strip() for line in step.splitlines()
                           if line.strip() and not line.strip().startswith(("- name:", "shell:"))]
                accepted += written == KEY_MAKER
        if text.count("secrets.TRACKING_LAB_KEY") != accepted:
            out.append("%s: the secret is in the reach of more than the key maker" % path.name)
        if re.search(r"toJSON\(\s*secrets\s*\)|secrets\[", text):
            out.append("%s: a secret is read by an expression nobody can follow" % path.name)
    return out


def test_only_the_key_maker_sees_the_secret():
    assert also_seen(ROOT / ".github" / "workflows") == []


def test_a_secret_somebody_else_can_read_is_found(tmp_path):
    name = "      - name: %s\n"
    env = "        env:\n          TRACKING_LAB_KEY: ${{ secrets.TRACKING_LAB_KEY }}\n"
    maker = name % "key" + env + "        run: python -m invisible_core.testing.tracking \"$RUNNER_TEMP/tracking-key\" >> \"$GITHUB_ENV\"\n"
    good = "jobs:\n  e2e:\n    steps:\n" + maker
    path = tmp_path / "ci.yml"
    path.write_text(good, encoding="utf-8")
    assert also_seen(tmp_path) == []
    for bad in (
        good + name % "install" + env + "        run: pip install -e .\n",
        good + name % "fetch and drive" + env + "        run: |\n          invisible-playwright fetch\n          pytest -m e2e\n",
        good.replace("        run: python -m", "        run: |\n          pip install cryptography\n          python -m"),
        good.replace("    steps:\n", "    env:\n      TRACKING_LAB_KEY: ${{ secrets.TRACKING_LAB_KEY }}\n    steps:\n"),
        "env:\n  OTHER: ${{ secrets.TRACKING_LAB_KEY }}\n" + good,
        good + name % "all of them" + "        env:\n          ALL: ${{ toJSON(secrets) }}\n        run: env\n",
    ):
        path.write_text(bad, encoding="utf-8")
        assert also_seen(tmp_path) != [], bad
