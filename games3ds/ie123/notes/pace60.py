"""Per-VBlank new-image pattern of both screens, original and with patch60.
    pace60.py <state> <frames> <keys|-> [--old]"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ie import make_emu, screens
a = [x for x in sys.argv[1:] if not x.startswith("--")]
st, n, keys = a[0], int(a[1]), (None if a[2] == "-" else a[2])
emu = make_emu(st, new3ds="--old" not in sys.argv)
if "--orig" not in sys.argv:
    from patch60 import apply
    apply(emu)
prev = screens(emu); t = b = ""
for f in range(n):
    emu.step(keys); cur = screens(emu)
    t += "1" if cur[0] != prev[0] else "0"; b += "1" if cur[1] != prev[1] else "0"; prev = cur
for i in range(0, n, 60):
    print(f"{i:4d} top {t[i:i+60]} {t[i:i+60].count('1'):2d}\n     bot {b[i:i+60]} {b[i:i+60].count('1'):2d}")
