"""Per-frame change pattern of the top screen from a state (1 = new image, 0 = repeat).

    .venv/bin/python games3ds/ie123/notes/pace.py <state> <frames> [touch_x touch_y]
"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ie import make_emu, screens  # noqa: E402
st, n = sys.argv[1], int(sys.argv[2])
t = (int(sys.argv[3]), int(sys.argv[4])) if len(sys.argv) > 4 else (50, 220)
emu = make_emu(st); emu.run(1)
prev = screens(emu); s = ""; b = ""
for f in range(1, n + 1):
    emu.touch = t if f % 90 < 6 else None
    emu.step(None)
    cur = screens(emu); s += "1" if cur[0] != prev[0] else "0"; b += "1" if cur[1] != prev[1] else "0"; prev = cur
for i in range(0, n, 60):
    print(f"{i:4d} top {s[i:i+60]} {s[i:i+60].count('1'):2d}\n     bot {b[i:i+60]} {b[i:i+60].count('1'):2d}")
