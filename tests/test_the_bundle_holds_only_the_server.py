"""The archive check of scripts/pack_bundle.py, fed the archives it must refuse.

The repository is the MCP bundle, and `.mcpbignore` says what stays out. An
ignore file is a list of what somebody thought to drop; the check in
`pack_bundle.py` is the other direction, a list of what may be IN, and it
refuses anything else. This test does not pack (that needs the mcpb CLI and
runs in the `bundle` CI job); it feeds the check the listings that matter: a
clean one, a `.env`, a test file, a doc, the icon's sibling assets, and a
secret hidden under an allowed prefix.
"""
from __future__ import annotations

import importlib.util
import pathlib
import subprocess
import sys
from types import SimpleNamespace

ROOT = pathlib.Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("pack_bundle", ROOT / "scripts" / "pack_bundle.py")
pack_bundle = importlib.util.module_from_spec(spec)
spec.loader.exec_module(pack_bundle)

CLEAN = ["manifest.json", "pyproject.toml", "README.md", "LICENSE", "assets/icon-400.png",
         "src/invisible_playwright_mcp/__init__.py", "src/invisible_playwright_mcp/__main__.py", "src/invisible_playwright_mcp/mcp/server.py",
         "src/invisible_playwright_mcp/ui/page.html"]


def test_a_clean_listing_passes():
    assert pack_bundle.archive_findings(CLEAN) == []


def test_the_check_refuses_what_must_not_ship():
    for extra, why in [
        (".env", "carries"),
        ("tests/test_x.py", "outside"),
        ("docs/page.md", "outside"),
        ("articles/a.md", "outside"),
        ("assets/laboro.png", "outside"),
        ("server.json", "outside"),
        (".github/workflows/ci.yml", "outside"),
        ("src/invisible_playwright_mcp/.env", "carries"),
        ("src/invisible_playwright_mcp/__pycache__/x.pyc", "carries"),
    ]:
        findings = pack_bundle.archive_findings(CLEAN + [extra])
        assert any(why in f for f in findings), (extra, findings)


def test_the_check_refuses_an_archive_missing_the_server():
    for gone in ("manifest.json", "pyproject.toml", "src/invisible_playwright_mcp/__main__.py", "assets/icon-400.png"):
        listing = [n for n in CLEAN if n != gone]
        assert any("missing" in f for f in pack_bundle.archive_findings(listing)), gone


def packed_with(monkeypatch, tmp_path, program):
    """What `main` runs to pack when the packer of the lock is `program`, and what it returns."""
    ran, real = [], subprocess.run

    def run(cmd, **kwargs):
        if cmd[0] == "git":  # the staging of the tree
            return real(cmd, **kwargs)
        ran.append(cmd)
        return SimpleNamespace(returncode=9, stdout="", stderr="")

    monkeypatch.setattr(pack_bundle, "MCPB", program)
    monkeypatch.setattr(subprocess, "run", run)
    monkeypatch.setattr(sys, "stdout", SimpleNamespace(write=lambda text: None, flush=lambda: None, reconfigure=lambda **kwargs: None))
    return pack_bundle.main(["--output", str(tmp_path / "out")]), ran


def test_the_packer_is_the_one_the_lock_installs(monkeypatch, tmp_path):
    name = "mcpb.cmd" if sys.platform == "win32" else "mcpb"
    assert pack_bundle.MCPB == ROOT / "ci" / "npm-lock" / "node_modules" / ".bin" / name
    program = tmp_path / name
    program.write_text("", encoding="utf-8")
    code, ran = packed_with(monkeypatch, tmp_path, program)
    assert code == 9 and [cmd[:2] for cmd in ran] == [[str(program), "pack"]]


def test_without_the_packer_of_the_lock_nothing_is_packed_and_nothing_is_fetched(monkeypatch, tmp_path):
    code, ran = packed_with(monkeypatch, tmp_path, tmp_path / "absent")
    assert code != 0 and ran == []
