"""`gate` is the one check the branch protection requires: a job it does not wait for stops nothing."""
import re
from pathlib import Path

CI = Path(__file__).resolve().parents[1] / ".github" / "workflows" / "ci.yml"


def _jobs():
    body = CI.read_text(encoding="utf-8").replace("\r\n", "\n").split("\njobs:\n", 1)[1]
    parts = re.split(r"(?m)^  ([A-Za-z0-9_-]+):\n", body)
    return dict(zip(parts[1::2], parts[2::2]))


def test_the_gate_waits_for_every_job_of_the_round():
    jobs = _jobs()
    needs = re.search(r"(?m)^    needs: \[(.*)\]$", jobs["gate"]).group(1).split(", ")
    assert sorted(needs) == sorted(set(jobs) - {"gate"})
    assert "    if: always()\n" in jobs["gate"]
    assert re.search(r"(?m)^      - id: verdict\n        uses: oss-invisible/core/\.github/actions/verdict@[0-9a-f]{40}$", jobs["gate"])
    assert "\n          needs: ${{ toJSON(needs) }}\n" in jobs["gate"]
    assert "\n      actions: read\n" in jobs["gate"]


def test_only_the_version_job_may_be_skipped():
    jobs = _jobs()
    assert [name for name, body in jobs.items() if name != "gate" and re.search(r"(?m)^    if:", body)] == ["version"]
    declared = re.findall(r"(?m)^          declared-skips: (.*)$", jobs["gate"])
    assert declared == ["${{ github.event_name != 'pull_request' && 'version' || '' }}"]
