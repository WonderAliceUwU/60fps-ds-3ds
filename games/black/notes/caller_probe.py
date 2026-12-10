"""Count callers (lr) of a function. python caller_probe.py <state> <addr> [frames]"""
import os, sys, collections
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "../../../tools"))
from ds import Emu
emu = Emu("roms/Pokemon Black.nds")
emu.load_state(sys.argv[1])
addr = int(sys.argv[2], 16)
n = int(sys.argv[3]) if len(sys.argv) > 3 else 60
c = collections.Counter()
emu.on_exec(addr, lambda e: c.update([hex(e.regs()["r14"])]))
emu.run(n)
for k, v in c.most_common(12): print(k, v)
