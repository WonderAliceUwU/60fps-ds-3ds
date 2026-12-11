"""Patched build: new bottom-screen images per second while a match plays itself (tap the left command
button every 90 frames, like autoplay.py). Prints one count per 60 VBlanks and the 60 fps share.

    IE_MATCH60=1 .venv/bin/python games3ds/ie123/notes/pacetap.py <state> <frames> [--orig]
"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ie import make_emu, screens  # noqa: E402
a = [x for x in sys.argv[1:] if not x.startswith("--")]
emu = make_emu(a[0])
if "--orig" not in sys.argv:
    from patch60 import apply; apply(emu)
prev = screens(emu)[1]; out = []; c = 0
for f in range(1, int(a[1]) + 1):
    emu.touch = (50, 220) if f % 90 < 6 else None
    emu.step(None)
    cur = screens(emu)[1]; c += cur != prev; prev = cur
    if f % 60 == 0:
        out.append(c); c = 0
print(" ".join(map(str, out)), f"| {sum(x >= 55 for x in out)}/{len(out)} seconds at ~60")
