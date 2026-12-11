"""Words that change while walking and freeze while standing (step / encounter counters).
    findwalk.py <state> <key> [--old]"""
import os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ie import make_emu
from heap import Heap
st, key = sys.argv[1], sys.argv[2]
emu = make_emu(st, new3ds="--old" not in sys.argv)
emu.run(6, key)
hs = [Heap(emu, 0x08000000, 0x10000000), Heap(emu, 0x00299000, 0x00430000), Heap(emu, 0x14000000, 0x1C000000)]
snap = lambda: np.concatenate([h.snap() for h in hs])
W = []
for i in range(12):
    W.append(snap()); emu.run(4, key)
emu.run(20)
S = []
for i in range(8):
    S.append(snap()); emu.run(4)
W, S = np.array(W).view(np.int32).astype(np.int64), np.array(S).view(np.int32).astype(np.int64)
addrs = np.concatenate([np.array([h.pages[j >> 10] + (j & 0x3FF) * 4 for j in range(len(h.pages) * 1024)]) for h in hs])
dw = np.diff(W, axis=0)
walk_changes = (dw != 0).sum(0) >= 8
mono = (dw >= 0).all(0) | (dw <= 0).all(0)
small = np.abs(W[0]) < 0x100000
stand_const = (S == S[0]).all(0)
m = walk_changes & mono & small & stand_const
print(m.sum())
for i in np.nonzero(m)[0][:80]:
    print(f"{addrs[i]:#x} walk {list(W[::3, i])} stand {S[0, i]}")
