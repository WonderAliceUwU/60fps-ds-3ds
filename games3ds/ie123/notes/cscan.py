"""Per-update counter scan during a cutscene (original build, cut.py autoplay taps): words/halfwords that
change by the same small step on every 30 Hz update for a while (timers, phase waits), then stop or reset.

    .venv/bin/python games3ds/ie123/notes/cscan.py <state> <phase> <from_frame> <updates> [lo-hi,...] [--min k] [--all (keep counters that run through the window)]
Default ranges: ina heap 0x08600000-0x08700000 and linear heap 0x14000000-0x16000000.
Prints address, size, step, first value, the frame (VBlank) the run started and stopped.
"""
import os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ie import make_emu  # noqa: E402
av = sys.argv[1:]
a = [x for i, x in enumerate(av) if not x.startswith("--") and not (i and av[i - 1] == "--min")]
st, phase, f0, n = a[0], int(a[1]), int(a[2]), int(a[3])
rng = [tuple(int(y, 0) for y in r.split("-")) for r in a[4].split(",")] if len(a) > 4 else \
    [(0x08600000, 0x08700000), (0x14000000, 0x16000000)]
mn = int(sys.argv[sys.argv.index("--min") + 1]) if "--min" in sys.argv else 5
emu = make_emu(st)
f = 0


def step():
    global f
    f += 1
    emu.touch = (50, 220) if (phase + f) % 90 < 6 else None
    emu.step(None)


while f < f0:
    step()
for lo, hi in rng:
    pass


def snap():
    return [np.frombuffer(emu.read_bytes(lo, hi - lo), np.uint8).copy() for lo, hi in rng]


S = [snap()]
for i in range(n):
    step(); step(); S.append(snap())
for ri, (lo, hi) in enumerate(rng):
    for typ, w in ((np.int32, 4), (np.int16, 2)):
        V = np.stack([s[ri].view(typ) for s in S]).astype(np.int64)
        D = np.diff(V, axis=0)
        nzc = (D != 0).sum(0)
        cand = np.nonzero(nzc >= mn)[0]
        for j in cand:
            col = D[:, j]
            nz = col[col != 0]
            c = nz[0]
            if abs(c) > 4 or c == 0:
                continue
            # one run of equal steps, then zeros or one reset
            idx = np.nonzero(col)[0]
            run = [k for k in idx if col[k] == c]
            other = [k for k in idx if col[k] != c]
            if len(run) < mn or len(other) > 1:
                continue
            if run[-1] - run[0] + 1 != len(run):
                continue
            if run[-1] == n - 1 and not other and run[0] == 0 and "--all" not in sys.argv:
                continue   # counts through the whole window: a free-running counter
            addr = lo + j * w
            if w == 2 and V.shape[1] and any(True for _ in []):
                pass
            print(f"{addr:08X} {'w' if w == 4 else 'h'} step {c:+d} v0 {V[0, j]} run f{f0 + 2 * run[0]}-f{f0 + 2 * run[-1] + 2}"
                  f" {'reset f%d' % (f0 + 2 * other[0] + 2) if other else ''} last {V[-1, j]}")
