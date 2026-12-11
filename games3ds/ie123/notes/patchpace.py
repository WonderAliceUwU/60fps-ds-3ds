"""Pace (per-frame change of both screens) and counters with code patches applied right after load.

    .venv/bin/python games3ds/ie123/notes/patchpace.py <state> <frames> <keys|-> [addr=word ...] [--old] [--shot tag]
"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ie import make_emu, screens, OUT  # noqa: E402
args = [a for a in sys.argv[1:] if not a.startswith("--")]
old = "--old" in sys.argv
tag = sys.argv[sys.argv.index("--shot") + 1] if "--shot" in sys.argv else None
if tag: args.remove(tag)
st, n, keys = args[0], int(args[1]), (None if args[2] == "-" else args[2])
emu = make_emu(st, new3ds=not old)
for p in args[3:]:
    a, w = p.split("="); emu.write(int(a, 0), int(w, 0), 4)
prev = screens(emu); t = b = ""; upd = []
for f in range(1, n + 1):
    emu.touch = (50, 220) if f % 90 < 6 and not old else None
    emu.step(keys)
    cur = screens(emu); t += "1" if cur[0] != prev[0] else "0"; b += "1" if cur[1] != prev[1] else "0"; prev = cur
    upd.append(emu.read(0x2b3b00))
    if tag and f % 30 == 0:
        emu.screenshot(os.path.join(OUT, f"{tag}_{f:04d}.png"))
for i in range(0, n, 60):
    print(f"{i:4d} top {t[i:i+60]} {t[i:i+60].count('1'):2d}\n     bot {b[i:i+60]} {b[i:i+60].count('1'):2d}")
print("swap counter deltas", [upd[i] - upd[i - 1] for i in range(1, 16)])
