"""LR (and a register) of every call of <func> during frames [a, a+n) of an autoplay replay (cut.py taps).
    .venv/bin/python games3ds/ie123/notes/cutcall.py <state> <phase> <a> <n> <func> [reg]"""
import os, sys
from collections import Counter
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ie import make_emu  # noqa: E402
from hook import callers  # noqa: E402
st, phase, a0, n, func = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4]), int(sys.argv[5], 0)
reg = sys.argv[6] if len(sys.argv) > 6 else None
emu = make_emu(st)
drain = callers(emu, func, reg=reg)
c = Counter()
for f in range(1, a0 + n):
    emu.touch = (50, 220) if (phase + f) % 90 < 6 else None
    emu.step(None)
    d = drain()
    if f >= a0:
        c.update(d)
for k, v in c.most_common(30):
    print(f"lr {k[0]:#x} {reg}={k[1]:#x} x{v}" if reg else f"lr {k:#x} x{v}")
