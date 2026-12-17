"""Roam the house (right, down, left, up...) for 640 frames. python roam.py <state> orig|patch [shot.png]
Prints logic steps and player x/z: both versions must match (no hang, same path, warps included)."""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "../../../tools"))
from ds import Emu
from codes import read_codes
e = Emu("roms/Pokemon - White Version 2.nds"); e.load_state(sys.argv[1])
if sys.argv[2] == "patch": e.set_codes(read_codes(os.path.join(os.path.dirname(__file__), "../codes.txt")))
n = [0]; e.on_exec(0x0217FFA4, lambda m: n.__setitem__(0, n[0] + 1))
plan = [("RIGHT", 64), ("DOWN", 96), ("RIGHT", 64), ("DOWN", 96), ("LEFT", 96), ("DOWN", 96), ("UP", 64), ("RIGHT", 64)]
for k, f in plan:
    for _ in range(f): e.step([k])
if len(sys.argv) > 3: e.screenshot(sys.argv[3])
print(sys.argv[2], "logic", n[0], "x", hex(e.read(0x0223DA28)), "z", hex(e.read(0x0223DA30)), "seqtbl", hex(e.read(0x021CA020)))
