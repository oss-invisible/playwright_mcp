"""The engine of a candidate round reaches every launch of the job that drives it.

A test that names no binary asks the core for the sealed engine. On a release
line that engine is not published yet, so the download answers 404 and the
fixture errors while the engine of the round sits on the same runner.
"""
import importlib.util
import pathlib

import pytest

ROOT = pathlib.Path(__file__).resolve().parents[1]

_spec = importlib.util.spec_from_file_location("ci_seed_engine_cache", ROOT / "scripts" / "ci_seed_engine_cache.py")
seed = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(seed)


def test_the_tree_is_the_directory_the_entry_is_relative_to(tmp_path):
    assert seed.tree_of(tmp_path / "firefox" / "firefox", "firefox/firefox") == tmp_path
    assert seed.tree_of(tmp_path / "firefox.exe", "firefox.exe") == tmp_path


def test_a_binary_that_is_not_the_entry_of_the_seal_is_refused(tmp_path):
    with pytest.raises(SystemExit):
        seed.tree_of(tmp_path / "other" / "firefox", "firefox/firefox")


def test_the_job_that_drives_the_engine_seeds_it_before_the_tests():
    job = (ROOT / ".github" / "workflows" / "ci.yml").read_text(encoding="utf-8")
    step = job.split("- name: the tools drive a real engine", 1)[1].split("\n  build:", 1)[0]
    assert "scripts/ci_seed_engine_cache.py" in step
    assert step.index("scripts/ci_seed_engine_cache.py") < step.index("-m e2e")
