"""Print player physics fields per game step under an input schedule. probe.py state 'sched' frames [obj]"""
import sys
sys.path.insert(0, "tools")
from ds import Emu
e = Emu("roms/Spider-Man Friend or Foe.nds"); e.load_state(sys.argv[1])
sched = eval(sys.argv[2]); n = int(sys.argv[3])
O = int(sys.argv[4], 16) if len(sys.argv) > 4 else 0x021A1D18
G = 0x02134294
last = e.read(G)
for f in range(n):
    e.step([k for s, d, k in sched if s <= f < s + d])
    g = e.read(G)
    if g != last:
        last = g
        p = [e.read(O + o, "s32") for o in (0x2C, 0x30, 0x34)]
        v = [e.read(O + o, "s32") for o in (0xFC, 0x100, 0x104)]
        a = [e.read(O + o, "s32") for o in (0x114, 0x118, 0x11C)]
        print(f"f{f:4d} g{g} pos {p} vel {v} acc {a} fl {e.read(O+0x155,'u8')}{e.read(O+0x15A,'u8')} max {[e.read(O+o,'s32') for o in (0x108,0x10C,0x110)]}")
