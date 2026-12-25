"""`ci/engine-candidate.json` points an engine line at the files of runs that expire: it leaves with the publication."""
import re
import time
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
POINTER = ROOT / "ci" / "engine-candidate.json"


def _on_index(version):
    url = f"https://pypi.org/pypi/invisible-playwright-mcp/{version}/json"
    for attempt in (1, 2, 3):
        try:
            with urllib.request.urlopen(url, timeout=60):
                return True
        except urllib.error.HTTPError as exc:
            if exc.code == 404:
                return False
            if attempt == 3:
                raise
        except OSError:
            if attempt == 3:
                raise
        time.sleep(10)


def test_the_engine_pointer_is_gone_once_the_version_is_published():
    if not POINTER.exists():
        return
    version = re.search(r'(?m)^version = "([^"]+)"', (ROOT / "pyproject.toml").read_text(encoding="utf-8")).group(1)
    assert not _on_index(version), f"{version} is published and {POINTER.name} is still here: the next change removes it"
