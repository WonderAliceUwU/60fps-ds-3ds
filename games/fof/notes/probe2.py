"""Per game step dump of physics fields (obj+0x114..0x15C) with or without codes. probe2.py [patch] 'sched' frames"""
import sys
sys.path.insert(0, "tools")
from ds import Emu
from codes import read_codes
e = Emu("roms/Spider-Man Friend or Foe.nds"); e.load_state("games/fof/states/1.dst")
if sys.argv[1] == "patch": e.set_codes(read_codes("games/fof/codes.txt"))
sched = eval(sys.argv[2]); n = int(sys.argv[3])
O = 0x021A1D18; G = 0x02134294
vals = {}
def pre(em):  # at integrator entry
    if em.regs()["r0"] != O: return
    vals['k'] = ([em.read(O+o,'s32') for o in (0x114,0x134,0x138,0x13C,0x140,0x144)], em.read(O+0x155,'u8'))
e.on_exec(0x02014100, pre)
last = e.read(G)
for f in range(n):
    e.step([k for s, d, k in sched if s <= f < s + d])
    g = e.read(G)
    if g != last:
        last = g
        print(f"f{f:4d} g{g} y {e.read(O+0x30,'s32')} k,dk,dir,spd,fl {vals.get('k')} st {e.read(O+0x3C,'s32')}")
