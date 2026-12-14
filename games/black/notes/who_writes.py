"""Who writes these words? python who_writes.py <state> <frames> <addr> [addr...] [--patch]
Prints each distinct (pc, lr) writer with a count and the value range."""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "../../../tools"))
from ds import Emu
from codes import read_codes
emu = Emu("roms/Pokemon Black.nds"); emu.load_state(sys.argv[1])
if "--patch" in sys.argv:
    emu.set_codes(read_codes(os.path.join(os.path.dirname(__file__), "../codes.txt")))
args = [a for a in sys.argv[3:] if not a.startswith("--")]
seen = {}
for a in args:
    A = int(a, 16)
    def cb(e, A=A):
        r = e.regs(); k = (A, r["r15"], r["r14"])
        seen[k] = seen.get(k, 0) + 1
    emu.on_write(A, cb)
emu.run(int(sys.argv[2]))
for (A, pc, lr), n in sorted(seen.items()):
    print(f"{A:08X} pc {pc:08X} lr {lr:08X} x{n}")
