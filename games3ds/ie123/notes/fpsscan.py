"""Run a state and report, per 30-VBlank window, how many frames changed on each screen.
~30/30 = 60 fps, ~15/30 = 30 fps. Saves a screenshot per window to out/ie123/scan_<f>.png.

    .venv/bin/python games3ds/ie123/notes/fpsscan.py <state> <frames> [mashA]
"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ie import make_emu, screens, OUT  # noqa: E402

st, n = sys.argv[1], int(sys.argv[2])
mash = len(sys.argv) > 3 and sys.argv[3] == "mash"
emu = make_emu(st)
emu.run(1)
prev = screens(emu)
ct = cb = 0
for f in range(1, n + 1):
    emu.step("A" if mash and f % 40 < 2 else None)
    cur = screens(emu)
    ct += cur[0] != prev[0]; cb += cur[1] != prev[1]
    prev = cur
    if f % 30 == 0:
        emu.screenshot(os.path.join(OUT, f"scan_{f:05d}.png"))
        print(f"{f:5d} top {ct:2d} bot {cb:2d}")
        ct = cb = 0
