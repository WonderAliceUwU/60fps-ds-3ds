"""Per-frame screen x/z of a moving NPC: does its drawn position change every frame?
Records the NPC's map position at every draw (normal and extra). python npc_probe.py <state> <slot> [--patch]"""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "../../../tools"))
from ds import Emu
from codes import read_codes
emu = Emu("roms/Pokemon Black.nds"); emu.load_state(sys.argv[1])
slot = int(sys.argv[2])
if "--patch" in sys.argv:
    emu.set_codes(read_codes(os.path.join(os.path.dirname(__file__), "../codes.txt")))
seen = []
def d(e):
    b = e.read(e.read(0x022757AC + 0x38) + 0x18) + slot * 0x100
    seen.append(((e.read(b + 0x44, 's32') >> 12), (e.read(b + 0x4C, 's32') >> 12)))
emu.on_exec(0x02188910, d)   # every draw (the extra one is called through the same entry)
emu.run(120)
print(" ".join(f"{x},{z}" for x, z in seen[:60]))
