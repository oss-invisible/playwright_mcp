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
    # A job removed together with its name in `needs` passes the line above: this one is named.
    assert "regressions-prove" in needs
    assert "    if: always()\n" in jobs["gate"]
    assert re.search(r"(?m)^      - id: verdict\n        uses: oss-invisible/core/\.github/actions/verdict@[0-9a-f]{40}$", jobs["gate"])
    assert "\n          needs: ${{ toJSON(needs) }}\n" in jobs["gate"]
    assert "\n      actions: read\n" in jobs["gate"]


def test_only_a_reused_round_skips_a_job():
    jobs = _jobs()
    # `short` is skipped when a proof is reused, `releases` carries the `if` that makes it run then.
    assert [name for name, body in jobs.items() if name != "gate" and re.search(r"(?m)^    if:", body)] == ["short", "releases"]
    declared = re.findall(r"(?m)^          declared-skips: (.*)$", jobs["gate"])
    assert declared == ["${{ needs.route.outputs.mode == 'reuse' && 'short, test, regressions-prove, e2e, build, bundle' || '' }}"]


def test_every_job_that_proves_something_waits_for_the_short_check():
    # The two that decide the round, the short check itself, the identity of the commits and the names we do not publish run first.
    first = {"image-windows", "route", "short", "noreply-identity", "published-names", "gate"}
    for name, body in _jobs().items():
        if name not in first:
            needs = re.search(r"(?m)^    needs: (.*)$", body)
            assert needs and "short" in re.findall(r"[A-Za-z0-9_-]+", needs.group(1)), name


def test_the_version_a_pull_request_proposes_is_judged_by_the_short_check():
    short = (CI.parent / "short.yml").read_text(encoding="utf-8").replace("\r\n", "\n")
    step = short.split("- name: the version this change proposes is still free\n", 1)[1].split("\n      - name:", 1)[0]
    assert "if: github.event_name == 'pull_request'" in step
    assert 'INVISIBLE_MCP_CHECK_VERSION: "1"' in step
    assert "tests/test_version_is_not_taken.py" in step


def test_a_new_row_of_the_registry_is_proved_on_the_old_code_on_both_systems():
    job = _jobs()["regressions-prove"]
    assert "        os: [ubuntu-latest, windows-latest]\n" in job
    assert "          fetch-depth: 0\n" in job
    # The judge and the registry to compare with come from the two mains, never from the tree of the change.
    assert "          repository: oss-invisible/core\n          ref: main\n          path: core-judge\n" in job
    assert 'git show origin/main:ci/regressions.json > "$d/main.json"' in job
    # Each command to its last character, and `prove` to the end of the step: a `|| :` or a `|| echo` after it, or a
    # line that follows it, would turn its red into green.
    judge = 'python core-judge/scripts/ci_regressions.py %s --registry ci/regressions.json --main-registry "$d/main.json"'
    assert "          " + judge % "check" + " --root .\n" in job
    assert ("          " + judge % "prove" + " \\\n"
            '            --repo "$GITHUB_REPOSITORY" --root . --os "$PROVE_OS" --junit "$d/prove-$PROVE_OS.xml"\n'
            "      - uses: actions/upload-artifact@") in job
    # A row may name a test that starts the engine, which skips without one and would then "pass" on the old code.
    assert "export STEALTHFOX_BINARY=" in job
    assert '--repo "$GITHUB_REPOSITORY" --root . --os "$PROVE_OS"' in job
    # Nothing on the way may be switched off or swallow a red: the only conditions are these two.
    assert re.findall(r"(?m)^[ -]+if: (.*)$", job) == ["steps.engine.outputs.mode == 'candidate'", "always()"]
    assert not re.search(r"continue-on-error|\|\| *true|set \+e", job)
