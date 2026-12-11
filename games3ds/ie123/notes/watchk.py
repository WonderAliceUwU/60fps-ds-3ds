"""Watchpoint with held keys:  watchk.py <state> <addr> <size> <skip> <frames> <keys|-> [--old] [--reads]"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from collections import Counter
from ie import make_emu
a = [x for x in sys.argv[1:] if not x.startswith("--")]
st, addr, size, skip, n, keys = a[0], int(a[1], 0), int(a[2]), int(a[3]), int(a[4]), (None if a[5] == "-" else a[5])
emu = make_emu(st, debug=True, new3ds="--old" not in sys.argv)
emu.run(skip, keys)
c = Counter(); first = {}
for kind, sz, val, va, pc, lr in emu.watch(addr, size, frames=n, keys=keys, reads="--reads" in sys.argv):
    k = (kind, va, pc, lr); c[k] += 1; first.setdefault(k, val)
for (kind, va, pc, lr), m in c.most_common(30):
    print(f"{kind} {va:#x} pc {pc:#x} lr {lr:#x} x{m} val {first[(kind, va, pc, lr)]:#x}")
