"""Detect and repair files macOS has evicted to iCloud, before Python trips over them.

With "Desktop & Documents" synced to iCloud and the disk nearly full, macOS evicts files
and leaves "dataless" placeholders. Reading one blocks on a network download, and Python
reads thousands of files on import, so `import scipy` looks hung for many minutes with no
output at all. `stat` does NOT trigger the download, so eviction is detectable in
milliseconds, and the files can then be fetched in parallel instead of one at a time.

stdlib only, and imported before anything heavy. Set CROWN_NO_PREFETCH=1 to disable.
"""

from __future__ import annotations

import os
import sys

SF_DATALESS = 0x40000000  # BSD file flag macOS sets on evicted files
MAX_FILES = 40_000        # bound the walk; this is a guard, not an audit


def find_evicted() -> list[str]:
    if sys.platform != "darwin":
        return []
    roots = {os.path.dirname(os.path.abspath(__file__))}
    roots.update(p for p in sys.path if p.endswith("site-packages") and os.path.isdir(p))
    evicted: list[str] = []
    seen = 0
    for root in roots:
        for here, _dirs, files in os.walk(root):
            for name in files:
                seen += 1
                if seen > MAX_FILES:
                    return evicted
                path = os.path.join(here, name)
                try:
                    if os.lstat(path).st_flags & SF_DATALESS:
                        evicted.append(path)
                except (OSError, AttributeError):
                    pass
    return evicted


def fetch(paths: list[str], workers: int = 48) -> None:
    from concurrent.futures import ThreadPoolExecutor

    def touch(path: str) -> None:
        try:
            with open(path, "rb") as fh:
                while fh.read(1 << 20):
                    pass
        except OSError:
            pass

    with ThreadPoolExecutor(workers) as pool:
        list(pool.map(touch, paths))


def heal() -> None:
    if os.environ.get("CROWN_NO_PREFETCH"):
        return
    evicted = find_evicted()
    if not evicted:
        return
    print(f"crown: {len(evicted)} files are evicted to iCloud (macOS 'dataless'); "
          "fetching them now - a one-time stall, not a hang...", file=sys.stderr, flush=True)
    fetch(evicted)
    print("crown: done. This will recur while the disk is nearly full. To stop it, move the\n"
          "       project out of ~/Documents (e.g. to ~/Code) or free some disk space.",
          file=sys.stderr, flush=True)
