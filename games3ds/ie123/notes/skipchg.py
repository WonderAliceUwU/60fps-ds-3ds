"""Patched build: which words change on passes where the match logic was skipped (per-pass code outside
the logic that may run 2x), from a state, with autoplay taps. Ring entries and the camera are skipped.

    .venv/bin/python games3ds/ie123/notes/skipchg.py <state> <from> <to> [lo hi]
"""
import os, sys
from collections import Counter
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
os.environ.setdefault("IE_MATCH60", "1")
from ie import make_emu  # noqa: E402
from patch60 import apply, MGR, ACC  # noqa: E402
a = sys.argv[1:]
st, f0, f1 = a[0], int(a[1]), int(a[2])
lo, hi = (int(a[3], 0), int(a[4], 0)) if len(a) > 4 else (0x08600000, 0x08660000)
RING = (MGR + 0xC00, MGR + 0x1E6C + 90 * 0x370)
e = make_emu(st); apply(e)
def tap(f):
    e.touch = (50, 220) if f % 90 < 6 else None
for f in range(1, f0):
    tap(f); e.step(None)
c = Counter(); ex = {}
for f in range(f0, f1):
    before = np.frombuffer(e.read_bytes(lo, hi - lo), np.uint32).copy()
    tap(f); e.step(None)
    if e.read(ACC + 4) != 1:     # logic ran this pass
        continue
    after = np.frombuffer(e.read_bytes(lo, hi - lo), np.uint32)
    for i in np.nonzero(before != after)[0]:
        ad = lo + 4 * int(i)
        if RING[0] <= ad < RING[1] or ad in (0x8609BA8, 0x8609BAC):
            continue
        c[ad] += 1; ex.setdefault(ad, (int(before[i]), int(after[i])))
for ad, k in sorted(c.items()):
    print(f"{ad:08X} x{k} {ex[ad][0]:#x} -> {ex[ad][1]:#x}")
