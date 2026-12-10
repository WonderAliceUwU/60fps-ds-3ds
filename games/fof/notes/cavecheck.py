"""Original game (no codes): report writes to the cave area 0x0237F000-0x02380000. cavecheck.py state frames 'sched'"""
import sys
sys.path.insert(0, "tools")
from ds import Emu
e = Emu("roms/Spider-Man Friend or Foe.nds"); e.load_state(sys.argv[1])
hits = {}
def f(em):
    r = em.regs(); hits[r["r15"]] = hits.get(r["r15"], 0) + 1
e.on_write(0x0237F000, f, 0x1000)
n = int(sys.argv[2]); sched = eval(sys.argv[3]) if len(sys.argv) > 3 else []
e.run(n, [tuple(x) for x in sched])
print("writes:", {hex(k): v for k, v in hits.items()} or "none")
print("nonzero words:", sum(1 for a in range(0x0237F000, 0x02380000, 4) if e.read(a)))
print([hex(a) for a in range(0x0237F000, 0x02380000, 4) if e.read(a)])
