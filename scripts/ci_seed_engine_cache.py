"""Put the engine of a candidate round where the product looks for it.

The round of a release line has the engine on disk before it is published
(`engine-candidate`, variable FF). A test that launches the browser the way a
user does, naming no binary, asks the core for the sealed engine, and the core
looks in its engine store before it downloads. This copies the tree there and
asks the core to adopt it, so the core verifies it against the seal of the
round and every launch, in this process or a child, gets the same engine.

    python scripts/ci_seed_engine_cache.py <path to the firefox executable>
"""
import platform
import shutil
import sys
from pathlib import Path


def tree_of(binary: Path, entry_rel: str) -> Path:
    """The directory that holds `binary` at `entry_rel`."""
    rel = Path(entry_rel)
    tree = binary.parents[len(rel.parts) - 1]
    if tree / rel != binary:
        raise SystemExit("%s does not end in %s: this is not the tree the seal describes" % (binary, entry_rel))
    return tree


def main(argv: list) -> int:
    from invisible_core.download import cache_dir_for_seal, ensure_binary
    from invisible_core.seal import active_seal

    seal = active_seal()
    binary = Path(argv[1]).resolve()
    tree = tree_of(binary, seal.asset_for(sys.platform, platform.machine()).entry_rel)
    shutil.copytree(tree, cache_dir_for_seal(seal), symlinks=True)
    print(ensure_binary())
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
