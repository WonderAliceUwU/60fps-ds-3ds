"""Keep the workshop small on disk. Git only ever holds codes, notes, tests and scripts.

    python tools/clean.py            # show what takes space
    python tools/clean.py roms       # delete copied ROMs (fetched again from the Retroid when needed)
    python tools/clean.py out        # delete out/ (Ghidra exports, screenshots; regenerable)
    python tools/clean.py all        # both

Never touches games/*/states or recordings: those are the player's play work. They are
stored xz-compressed (~1.3 MB each) and are not in git.
"""
from __future__ import annotations

import os
import shutil
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def size(path: str) -> int:
    if os.path.isfile(path):
        return os.path.getsize(path)
    total = 0
    for d, _, files in os.walk(path):
        for f in files:
            fp = os.path.join(d, f)
            if not os.path.islink(fp):
                total += os.path.getsize(fp)
    return total


def mb(n: int) -> str:
    return f"{n / 1e6:8.1f} MB"


def report():
    tracked = subprocess.run(["git", "-C", ROOT, "ls-files", "-z"], capture_output=True, text=True).stdout
    git_files = sum(size(os.path.join(ROOT, f)) for f in tracked.split("\0") if f)
    rows = [("tracked by git", git_files), (".git (history)", size(os.path.join(ROOT, ".git"))),
            ("roms/ (temporary)", size(os.path.join(ROOT, "roms"))),
            ("out/ (regenerable)", size(os.path.join(ROOT, "out"))),
            (".venv/ (Python packages)", size(os.path.join(ROOT, ".venv")))]
    games = os.path.join(ROOT, "games")
    for g in sorted(os.listdir(games)):
        for sub in ("states", "recordings"):
            p = os.path.join(games, g, sub)
            if os.path.isdir(p) and os.listdir(p):
                rows.append((f"games/{g}/{sub} (not in git)", size(p)))
    for name, n in rows:
        print(f"{mb(n)}  {name}")


def remove(sub: str):
    p = os.path.join(ROOT, sub)
    if os.path.isdir(p):
        freed = size(p)
        shutil.rmtree(p)
        print(f"deleted {sub}/ ({mb(freed).strip()})")


def main():
    cmd = sys.argv[1] if len(sys.argv) > 1 else "report"
    if cmd == "report":
        report()
    elif cmd in ("roms", "out", "all"):
        for sub in (["roms", "out"] if cmd == "all" else [cmd]):
            remove(sub)
    else:
        raise SystemExit(__doc__)


if __name__ == "__main__":
    main()
