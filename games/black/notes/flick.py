"""Flicker finder: drive a script (nav.py syntax) with the patch, then stand still N frames and report
how many frames differ from the previous one and whether frames alternate (A B A B).
python flick.py <state> "<script>" [idle frames=40] [--orig] [--shots prefix]"""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "../../../tools"))
from ds import Emu
from codes import read_codes
import numpy as np
a = [x for i, x in enumerate(sys.argv[1:]) if not x.startswith("--") and sys.argv[i] not in ("--codes", "--shots")]
src, script = a[0], a[1]; idle = int(a[2]) if len(a) > 2 else 40
shots = sys.argv[sys.argv.index("--shots") + 1] if "--shots" in sys.argv else None
emu = Emu("roms/Pokemon Black.nds"); emu.load_state(src)
if "--orig" not in sys.argv:
    emu.set_codes(read_codes(sys.argv[sys.argv.index("--codes") + 1] if "--codes" in sys.argv else os.path.join(os.path.dirname(__file__), "../codes.txt")))
def hold(k, n):
    for _ in range(n): emu.step(k.split("+") if k else [])
for item in script.split():
    if item.isdigit(): hold("", int(item))
    elif item.startswith("touch:"):
        x, y = map(int, item[6:].split(",")); emu.e.input.touch_set_pos(x, y); hold("", 6)
        emu.e.input.touch_release(); hold("", 20)
    elif ":" in item:
        k, n = item.split(":"); hold(k, int(n))
    else:
        k, m = (item.rsplit("x", 1) if "x" in item and item.rsplit("x", 1)[1].isdigit() else (item, "1"))
        for _ in range(int(m)): hold(k, 6); hold("", 20)
fr = []
for i in range(idle):
    emu.step(); fr.append(np.asarray(emu.e.screenshot()).astype(int))
    if shots and i < 8: emu.screenshot(f"{shots}{i}.png")
d1 = [int((fr[i] != fr[i-1]).any(axis=-1).sum()) for i in range(1, len(fr))]
d2 = [int((fr[i] != fr[i-2]).any(axis=-1).sum()) for i in range(2, len(fr))]
print("diff prev :", d1)
print("diff prev2:", d2)
