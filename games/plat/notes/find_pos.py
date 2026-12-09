"""Find the player's position in RAM: walk Up 1 tile, then 1 more, diff main RAM."""
import sys, os, struct
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "../../../tools"))
from ds import Emu
e = Emu("roms/Pokemon Platinum.nds")
e.load_state("games/plat/states/4.dst")
def snap():
    b = bytes(e.mem.unsigned[0x02000000:0x02400000])
    return struct.unpack("<%di" % (len(b)//4), b)
e.run(40, inputs=[(0, 6, "UP")])  # face up
e.run(30)
s0 = snap()
e.run(40, inputs=[(0, 12, "UP")]); s1 = snap()
e.run(40, inputs=[(0, 12, "UP")]); s2 = snap()
for i, (a, b, c) in enumerate(zip(s0, s1, s2)):
    d1, d2 = b - a, c - b
    if d1 == d2 and d1 != 0 and abs(d1) <= 0x40000 and (abs(d1) in (1, 16, 32) or d1 % 0x1000 == 0):
        print(f"{0x02000000+4*i:08X} {a} {b} {c} d={d1}")
