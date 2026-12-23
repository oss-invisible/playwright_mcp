"""A test that asks for a viewport of fixed numbers declares its seed.

A session refuses a viewport its declared screen cannot hold, and the screen is
the seed's. With a drawn seed such a test passes or fails with the draw: one
asking 800x600 failed on a seed whose usable area is 1280x599 CSS pixels.
"""
from __future__ import annotations

import ast
from pathlib import Path

TESTS = Path(__file__).resolve().parent


def _fixed_without_seed(source: str) -> list:
    """The functions that call `set_viewport_size` with literal numbers and
    pass no `seed=` anywhere in their body."""
    found = []
    for fn in ast.walk(ast.parse(source)):
        if not isinstance(fn, (ast.FunctionDef, ast.AsyncFunctionDef)):
            continue
        calls = [n for n in ast.walk(fn) if isinstance(n, ast.Call)]
        fixed = any(
            isinstance(c.func, ast.Attribute) and c.func.attr == "set_viewport_size"
            and any(isinstance(n, ast.Constant) and type(n.value) is int
                    for a in [*c.args, *(k.value for k in c.keywords)]
                    for n in ast.walk(a))
            for c in calls)
        seeded = any(k.arg == "seed" for c in calls for k in c.keywords)
        if fixed and not seeded:
            found.append(fn.name)
    return found


def test_the_check_tells_a_seeded_viewport_from_a_drawn_one():
    drawn = ("async def test_x():\n"
             "    s = StealthSession(headless=True)\n"
             "    await s.page().set_viewport_size({'width': 800, 'height': 600})\n")
    assert _fixed_without_seed(drawn) == ["test_x"]
    assert _fixed_without_seed(drawn.replace("headless=True", "seed=1")) == []


def test_every_fixed_viewport_declares_its_seed():
    bad = ["%s::%s" % (path.relative_to(TESTS).as_posix(), name)
           for path in sorted(TESTS.rglob("*.py"))
           for name in _fixed_without_seed(path.read_text(encoding="utf-8"))]
    assert not bad, "set_viewport_size with fixed numbers and a drawn seed: %s" % bad
