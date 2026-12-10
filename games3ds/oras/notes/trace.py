"""Print values per VBlank: trace.py <state> <frames> <addr[:type]>... (type f32 default; u32/u16/u8)"""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
sys.path.insert(0, os.path.join(ROOT, "games3ds", "tools"))
from emu3ds import Emu3DS  # noqa: E402

st, n = sys.argv[1], int(sys.argv[2])
specs = [(int(a.split(":")[0], 16), (a.split(":") + ["f32"])[1]) for a in sys.argv[3:]]
emu = Emu3DS(os.path.join(ROOT, "roms", "Pokemon Omega Ruby.3ds"))
emu.load_state(st)
rows = []
for f in range(n):
    emu.step(None)
    rows.append([emu.read(a, t) for a, t in specs])
for (a, t), col in zip(specs, zip(*rows)):
    fmt = (lambda v: f"{v:.4g}") if t == "f32" else (lambda v: f"{v:x}")
    print(f"{a:08X}", " ".join(fmt(v) for v in col))
