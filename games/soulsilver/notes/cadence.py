"""Frames per tile while holding a direction: prints the frame at which the player's z (fx32) reaches each
new tile. One mode per process.   cadence.py original|patch <state> <keys> <frames> [addr]"""
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "../../../tools"))
from ds import Emu
from codes import read_codes
mode, st, keys, n = sys.argv[1], sys.argv[2], sys.argv[3], int(sys.argv[4])
addr = int(sys.argv[5], 16) if len(sys.argv) > 5 else 0x022A1FDC
e = Emu("roms/Pokemon SoulSilver.nds")
e.load_state(f"games/soulsilver/states/{st}.dst")
if mode == "patch": e.set_codes(read_codes("games/soulsilver/codes.txt"))
e.run(4)
steps = [0]
e.on_exec(0x02000E28, lambda em: steps.__setitem__(0, steps[0] + 1))
sm = []
z0 = e.read(addr, "s32"); last = z0 >> 16; marks = []; trace = []
for f in range(n):
    e.run(1, inputs=[(0, 1, keys)])
    z = e.read(addr, "s32")
    trace.append((z - z0) / 65536)
    if z >> 16 != last and z % 0x10000 == 0:
        marks.append(f); sm.append(steps[0]); last = z >> 16
d = [b - a for a, b in zip(marks, marks[1:])]
print(mode, "tile frames", marks, "gaps", d, "steps/tile", [b - a for a, b in zip(sm, sm[1:])])
if "-v" in sys.argv: print(" ".join("%.2f" % t for t in trace))
