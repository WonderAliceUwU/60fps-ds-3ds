"""Smoke test: walk with/without the patch. python smoke.py <state> [orig|patch]
Prints logic steps, extra draws, frames whose picture changed, player x."""
import os, sys, zlib
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "../../../tools"))
sys.path.insert(0, os.path.dirname(__file__))
from ds import Emu
from codes import read_codes
from cave import EXTRA_BLX
e = Emu("roms/Pokemon - White Version 2.nds"); e.load_state(sys.argv[1])
if sys.argv[2] == "patch": e.set_codes(read_codes(os.path.join(os.path.dirname(__file__), "../codes.txt")))
n = {"L": 0, "X": 0}
e.on_exec(0x0217FFA4, lambda m: n.__setitem__("L", n["L"] + 1))
e.on_exec(EXTRA_BLX, lambda m: n.__setitem__("X", n["X"] + 1))
prev, ch = None, 0
for i in range(96):
    e.step(["LEFT"] if i < 48 else ["RIGHT"])
    h = zlib.crc32(e.e.screenshot().crop((0, 0, 256, 192)).tobytes()); ch += h != prev; prev = h
print(sys.argv[2], "logic", n["L"], "extra", n["X"], "changed frames", ch, "/96 x", hex(e.read(0x0223DA28)))
