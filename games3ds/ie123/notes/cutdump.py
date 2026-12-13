"""Dump words of guest memory ranges at given frames of a cut.py replay (original or --patch).
    .venv/bin/python games3ds/ie123/notes/cutdump.py <state> <phase> <frames,...> <lo-hi,...> [--patch]"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ie import make_emu  # noqa: E402
av = sys.argv[1:]
st, phase = av[0], int(av[1])
fr = [int(x) for x in av[2].split(",")]
rng = [tuple(int(y, 0) for y in r.split("-")) for r in av[3].split(",")]
emu = make_emu(st)
if "--patch" in av:
    from patch60 import apply
    apply(emu)
for f in range(1, max(fr) + 1):
    emu.touch = (50, 220) if (phase + f) % 90 < 6 else None
    emu.step(None)
    if f in fr:
        for lo, hi in rng:
            ws = [emu.read(a) for a in range(lo, hi, 4)]
            print(f, f"{lo:08X}", " ".join(f"{w:x}" for w in ws))
