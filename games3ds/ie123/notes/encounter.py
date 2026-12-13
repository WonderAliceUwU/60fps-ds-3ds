"""Random-walk outdoors until the screen stops looking like the field (an encounter), then save a state.

    .venv/bin/python games3ds/ie123/notes/encounter.py <in_state> <out_state> [max_frames]
"""
import os, random, sys
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
sys.path.insert(0, os.path.join(ROOT, "games3ds", "tools"))
import numpy as np
from emu3ds import Emu3DS
OUT = os.path.join(ROOT, "out", "ie123")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ie import make_emu  # noqa: E402
emu = make_emu(sys.argv[1], new3ds=os.environ.get("OLD3DS") is None)   # env IE_SAVEDIR picks the save copy
maxf = int(sys.argv[3]) if len(sys.argv) > 3 else 20000
random.seed(1)
shot = os.path.join(OUT, "enc.png")
def topmap_changed():
    emu.screenshot(shot)
    from PIL import Image
    a = np.asarray(Image.open(shot).convert("RGB"), dtype=np.int16)
    # the top screen shows the area map with a label at (0..165, 0..20); during field it's stable
    return a[25:215, 75:325].mean(axis=(0, 1))
emu.run(3); base = topmap_changed()
f = 0
while f < maxf:
    d = random.choice(["UP", "DOWN", "LEFT", "RIGHT", "UP+LEFT", "UP+RIGHT", "DOWN+LEFT", "DOWN+RIGHT"])
    n = random.randint(40, 160)
    for _ in range(n):
        emu.step(d + "+B"); f += 1   # B = run (harmless if not)
    m = topmap_changed()
    if np.abs(m - base).max() > 40:
        print("change at", f, m, base)
        break
emu.save_state(sys.argv[2]); print("frames", f, "state", sys.argv[2])
