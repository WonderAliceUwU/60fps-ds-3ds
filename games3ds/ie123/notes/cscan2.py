"""Looser cutscene counter scan (original build, cut.py taps): words/halfwords/bytes that only move during
[from, from + 2*updates] by small same-sign steps (|step| <= maxstep), at least k times.

    .venv/bin/python games3ds/ie123/notes/cscan2.py <state> <phase> <from> <updates> [lo-hi,...] [--k 3] [--max 2]
"""
import os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ie import make_emu  # noqa: E402
av = sys.argv[1:]
opt = lambda k, d: av[av.index(k) + 1] if k in av else d
a = [x for i, x in enumerate(av) if not x.startswith("--") and not (i and av[i - 1].startswith("--"))]
st, phase, f0, n = a[0], int(a[1]), int(a[2]), int(a[3])
rng = [tuple(int(y, 0) for y in r.split("-")) for r in a[4].split(",")] if len(a) > 4 else \
    [(0x002B39A8, 0x00430000), (0x08000000, 0x08800000), (0x14000000, 0x16000000)]
K, MX = int(opt("--k", "3")), int(opt("--max", "2"))
emu = make_emu(st)
f = 0


def step():
    global f
    f += 1
    emu.touch = (50, 220) if (phase + f) % 90 < 6 else None
    emu.step(None)


while f < f0:
    step()
snap = lambda: [np.frombuffer(emu.read_bytes(lo, hi - lo), np.uint8).copy() for lo, hi in rng]
S = [snap()]
for i in range(n):
    step(); step(); S.append(snap())
for ri, (lo, hi) in enumerate(rng):
    for typ, w in ((np.int32, 4), (np.int16, 2), (np.int8, 1)):
        V = np.stack([s[ri].view(typ) for s in S]).astype(np.int32)
        D = np.diff(V, axis=0)
        nz = (D != 0).sum(0)
        pos = ((D > 0) & (D <= MX)).sum(0); neg = ((D < 0) & (D >= -MX)).sum(0)
        ok = (nz >= K) & ((pos == nz) | (neg == nz)) & (nz < n)
        for j in np.nonzero(ok)[0]:
            if w < 4 and ok_prev(j, w) if False else False:
                pass
            ch = [f0 + 2 * k + 2 for k in np.nonzero(D[:, j])[0]]
            print(f"{lo + j * w:08X} {w} v0 {V[0, j]} last {V[-1, j]} n {len(ch)} frames {ch[0]}..{ch[-1]}")
