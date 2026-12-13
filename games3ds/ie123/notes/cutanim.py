"""Event3D anim entries per frame (state byte +0xD, anim frame [[entry+0x10]+0x934]) for a cut.py replay.
    .venv/bin/python games3ds/ie123/notes/cutanim.py <state> <phase> <from> <to> [--patch] [--n 4]"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ie import make_emu  # noqa: E402
av = sys.argv[1:]
st, phase, a0, a1 = av[0], int(av[1]), int(av[2]), int(av[3])
N = int(av[av.index("--n") + 1]) if "--n" in av else 4
emu = make_emu(st)
if "--patch" in av:
    from patch60 import apply
    apply(emu)
for f in range(1, a1 + 1):
    emu.touch = (50, 220) if (phase + f) % 90 < 6 else None
    emu.step(None)
    if f < a0:
        continue
    m = emu.read(0x086098C0); e = emu.read(m + 0xC) if m else 0
    row = []
    for i in range(min(N, emu.read(m + 4)) if e else 0):
        en = e + 0x1C * i; s = emu.read(en + 0xD, "u8"); o = emu.read(en + 0x10)
        row.append(f"{s}:{emu.read(o + 0x934, 's32') if o else '-'}")
    print(f, emu.read(0x08609B80), " ".join(row))
