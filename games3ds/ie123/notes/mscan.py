"""Per-update counter scan of the match heap (original build): words/halfwords that change by a constant
step every update (timers, clocks, phases), grouped by player slot.

    .venv/bin/python games3ds/ie123/notes/mscan.py <state> <updates> [lo hi] [--min 0.8]

Snapshots lo..hi every 2 VBlanks (one 30 Hz update). Player objects: stride 0x188 from PL0.
"""
import os, sys
from collections import Counter, defaultdict
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ie import make_emu  # noqa: E402

PL0, STRIDE, NPL = 0x863ADC0, 0x188, 23   # players (manager+0xB40 list; the ball 0x863AD60 is 0x60 before)

a = [x for x in sys.argv[1:] if not x.startswith("--")]
st, n = a[0], int(a[1])
lo, hi = (int(a[2], 0), int(a[3], 0)) if len(a) > 3 else (0x8600000, 0x8660000)
mn = float(sys.argv[sys.argv.index("--min") + 1]) if "--min" in sys.argv else 0.8
emu = make_emu(st)
snaps = []
for i in range(n + 1):
    snaps.append(np.frombuffer(emu.read_bytes(lo, hi - lo), np.uint8).copy())
    emu.step(None); emu.step(None)
S = np.stack(snaps)
out = []
for typ, w in ((np.int32, 4), (np.int16, 2)):
    v = S.view(typ).astype(np.int64)
    d = np.diff(v, axis=0)
    for j in range(v.shape[1]):
        col = d[:, j]
        nz = col[col != 0]
        if len(nz) < mn * n:
            continue
        c, k = Counter(nz.tolist()).most_common(1)[0]
        if k >= mn * n and abs(c) <= 0x4000:
            out.append((lo + j * w, w, c, int(v[0, j]), int(v[-1, j])))
seen = set()
groups = defaultdict(list)
for addr, w, c, v0, v1 in sorted(out):
    if w == 2 and (addr & ~3) in seen:
        continue
    if w == 4:
        seen.add(addr)
    if PL0 <= addr < PL0 + STRIDE * NPL:
        slot, off = divmod(addr - PL0, STRIDE)
        groups[(off, w, c)].append(slot)
    else:
        print(f"{addr:08X} {'w' if w == 4 else 'h'} step {c:+d}  {v0} -> {v1}")
for (off, w, c), slots in sorted(groups.items()):
    print(f"slot+{off:03X} {'w' if w == 4 else 'h'} step {c:+d}  slots {slots}")
