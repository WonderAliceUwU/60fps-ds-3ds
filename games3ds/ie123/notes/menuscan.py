"""Per-update counter scan for menus/dialogs (original build): halfwords that step by the same small amount (|step| <= --max, default 1) on every
30 Hz update for a while inside a window of a key script, with the VBlanks their run started and stopped.

    .venv/bin/python games3ds/ie123/notes/menuscan.py <state> "<KEYS*n,...>" <from> <to> [lo-hi,...] [--min k] [--max step] [--old]

Snapshots every 2 VBlanks (updates land on even VBlanks from these states: check the 1/0 pace first).
Default ranges: ina heap 0x08600000-0x08700000, bss 0x2B39A8-0x430000, linear heap 0x14000000-0x16000000.
"""
import os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ie import make_emu  # noqa: E402
av = sys.argv[1:]
opt = lambda k, d: av[av.index(k) + 1] if k in av else d  # noqa: E731
a = [x for i, x in enumerate(av) if not x.startswith("--") and not (i and av[i - 1] in ("--min", "--max"))]
st, script, f0, f1 = a[0], a[1], int(a[2]), int(a[3])
rng = [tuple(int(y, 0) for y in r.split("-")) for r in a[4].split(",")] if len(a) > 4 else \
    [(0x08600000, 0x08700000), (0x002B39A8, 0x00430000), (0x14000000, 0x16000000)]
K = int(opt("--min", "4"))
MAXS = int(opt("--max", "1"))
seq = []
for step in script.split(","):
    k, n = step.rsplit("*", 1)
    seq += [None if k == "-" else k] * int(n)
emu = make_emu(st, new3ds="--old" not in av)


def snap():
    out = []
    for lo, hi in rng:
        lo &= ~0xFFF
        buf = bytearray()
        for p in range(lo, hi, 0x1000):
            h = emu.host(p)
            buf += emu.read_bytes(p, 0x1000) if h else bytes(0x1000)
        out.append(np.frombuffer(bytes(buf), np.int16).copy())
    return out


prev = step = run = start = None
res = []
for f, k in enumerate(seq, 1):
    emu.step(k)
    if f < f0 or f > f1 or (f - f0) % 2:
        continue
    cur = snap()
    if prev is not None:
        for i, (c, p) in enumerate(zip(cur, prev)):
            d = (c - p).astype(np.int32)
            if step is None:
                step = [np.zeros(len(x), np.int32) for x in cur]
                run = [np.zeros(len(x), np.int32) for x in cur]
                start = [np.zeros(len(x), np.int32) for x in cur]
            nz = (d != 0) & (np.abs(d) <= MAXS)
            ok = nz & (d == step[i])
            new = nz & ~ok
            ended = ~ok & ~new & (run[i] >= K)
            for j in np.nonzero(ended)[0]:
                res.append((rng[i][0] & ~0xFFF) + 2 * j and ((rng[i][0] & ~0xFFF) + 2 * int(j), int(step[i][j]), int(start[i][j]), f, int(run[i][j]), int(p[j])))
            run[i] = np.where(ok, run[i] + 1, np.where(new, 1, 0))
            start[i] = np.where(new, f - 2, start[i])
            step[i] = np.where(nz, d, 0)
    prev = cur
for i in range(len(rng)):
    for j in np.nonzero(run[i] >= K)[0]:
        res.append(((rng[i][0] & ~0xFFF) + 2 * int(j), int(step[i][j]), int(start[i][j]), -1, int(run[i][j]), int(prev[i][j])))
res.sort(key=lambda r: (r[3], r[0]))
print(f"{len(res)} runs of >= {K} updates (addr, step, from VBlank, to VBlank (-1 = still running), updates, last value)")
for r in res[:300]:
    print(f"  {r[0]:08X} {r[1]:+d} {r[2]:4d} {r[3]:4d} {r[4]:3d} {r[5]}")
