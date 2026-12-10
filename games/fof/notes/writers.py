"""Who writes these addresses while holding a key? usage: writers.py state KEY frames addr..."""
import sys
sys.path.insert(0, "tools")
from ds import Emu
e = Emu("roms/Spider-Man Friend or Foe.nds"); e.load_state(sys.argv[1])
key, n = sys.argv[2], int(sys.argv[3])
seen = {}
def mk(a):
    def f(em):
        r = em.regs(); k = (a, r["r15"], r["r14"]); seen[k] = seen.get(k, 0) + 1
    return f
for s in sys.argv[4:]:
    e.on_write(int(s, 16), mk(int(s, 16)))
e.run(n, [(0, n, key)] if key != "-" else [])
for k, v in sorted(seen.items()): print(f"{k[0]:08X} pc {k[1]:08X} lr {k[2]:08X} x{v}")
