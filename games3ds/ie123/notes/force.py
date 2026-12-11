"""pace.py with a word forced every VBlank: prints top-screen change pattern and saves screenshots.

    .venv/bin/python games3ds/ie123/notes/force.py <state> <frames> <addr> <value> [tag]
"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ie import make_emu, screens, OUT  # noqa: E402
st, n, addr, val = sys.argv[1], int(sys.argv[2]), int(sys.argv[3], 0), int(sys.argv[4], 0)
tag = sys.argv[5] if len(sys.argv) > 5 else "force"
emu = make_emu(st); emu.run(1)
prev = screens(emu)[0]; s = ""
for f in range(1, n + 1):
    emu.touch = (50, 220) if f % 90 < 6 else None
    if val >= 0:
        emu.write(addr, val, 4)
    emu.step(None)
    cur = screens(emu)[0]; s += "1" if cur != prev else "0"; prev = cur
    if f % 30 == 0:
        emu.screenshot(os.path.join(OUT, f"{tag}_{f:04d}.png"))
for i in range(0, n, 60):
    print(f"{i:4d} {s[i:i+60]}  {s[i:i+60].count('1')}")
