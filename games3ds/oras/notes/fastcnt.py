"""List integer counters that still step +-1 on consecutive VBlanks under 60 Hz + patch60 (they should
step every other VBlank): fastcnt.py <state> <from> <to> [minrun]. Global update/VBlank counters show up
too (0x08C3EFA4...)."""
import os
import sys

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
sys.path[:0] = [os.path.join(ROOT, "games3ds", "tools"), os.path.dirname(os.path.abspath(__file__))]
from emu3ds import Emu3DS  # noqa: E402
from heap import Heap  # noqa: E402
from patch60 import apply  # noqa: E402

st, a, b = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
minrun = int(sys.argv[4]) if len(sys.argv) > 4 else 6
emu = Emu3DS(os.path.join(ROOT, "roms", "Pokemon Omega Ruby.3ds"))
emu.run(1)
emu.load_state(st)
apply(emu)
h = Heap(emu)
prev = None
best = run = start = bs = None
for f in range(1, b + 1):
    emu.write(0x08C650C1, 0, 1)
    emu.step(None)
    if f < a:
        continue
    cur = h.snap().view(np.uint16 if os.environ.get("U16") else np.uint32).astype(np.int64)
    if prev is not None:
        d = cur - prev
        m = (np.abs(d) == 1) & (cur < 0x10000) & (cur >= 0)
        run = np.where(m, run + 1, 0) if run is not None else m.astype(int)
        if best is None:
            best = run.copy(); bs = np.full(run.size, f)
        upd = run > best
        bs = np.where(upd, f - run + 1, bs)
        best = np.maximum(best, run)
    prev = cur
for i in np.nonzero(best >= minrun)[0]:
    a = h.addr(i // 2) + 2 * (i % 2) if os.environ.get("U16") else h.addr(i)
    print(f"{a:08X} run {best[i]} from VBlank {bs[i]}")
