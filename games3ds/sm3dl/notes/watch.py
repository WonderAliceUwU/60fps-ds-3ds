"""Watchpoint: who reads/writes an address. Usage: watch.py <state> <addr> <size> <frames> [r|w] [keys|S=x,y] [pre-frames]"""
import os, sys
from collections import Counter
sys.path.insert(0, os.path.dirname(__file__))
import sm
st, addr, size, frames = sys.argv[1], int(sys.argv[2], 16), int(sys.argv[3]), int(sys.argv[4])
reads = len(sys.argv) > 5 and sys.argv[5] == "r"
keys = sys.argv[6] if len(sys.argv) > 6 else None
pre = int(sys.argv[7]) if len(sys.argv) > 7 else 0
emu = sm.make_emu(os.path.join(sm.STATES, st + ".st"), debug=True)
if keys and keys.startswith("S="):
    emu.stick = tuple(map(float, keys[2:].split(","))); keys = None
emu.run(pre, keys=keys)
c = Counter()
vals = Counter()
for kind, sz, value, vaddr, pc, lr in emu.watch(addr, size, frames=frames, keys=keys, reads=reads):
    c[(kind, hex(vaddr), hex(pc), hex(lr))] += 1
    vals[(kind, hex(vaddr), value)] += 1
for k, n in c.most_common(30):
    print(n, *k)
print("values:", vals.most_common(12))
