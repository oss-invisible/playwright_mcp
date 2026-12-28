"""The workflow job that drives a real engine passes the laboratory secret, and no other job does.

A browser of this version starts only with a key. The rule is ``invisible_core.testing.workflows``; the lists are of the
jobs of this repository.
"""
from __future__ import annotations

import pathlib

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


def test_every_job_that_opens_the_engine_passes_the_key_and_no_other():
    assert workflows.problems(ROOT / ".github" / "workflows", opens=OPENS, closed=CLOSED) == []
