"""Who calls OS_Halt (0x020882D4) and how often per frame. python halt_probe.py <state> [frames]"""
import os, sys, collections
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "../../../tools"))
from ds import Emu
emu = Emu("roms/Pokemon Black.nds")
emu.load_state(sys.argv[1])
n = int(sys.argv[2]) if len(sys.argv) > 2 else 120
c = collections.Counter()
def h(e):
    r = e.regs(); c[(hex(r["r14"]))] += 1
emu.on_exec(0x020882D4, h)
emu.run(n)
for k, v in c.most_common(10): print(k, v)
