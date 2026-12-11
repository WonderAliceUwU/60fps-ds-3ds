"""Find candidate position words: walk with a key, keep words (int32 or float) that change every update
and move monotonically. findpos.py <state> <key> [--old]"""
import os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ie import make_emu
from heap import Heap
st, key = sys.argv[1], sys.argv[2]
emu = make_emu(st, new3ds="--old" not in sys.argv)
emu.run(10, None if key == "-" else key)
hs = [Heap(emu, 0x08000000, 0x10000000), Heap(emu, 0x00299000, 0x00420000), Heap(emu, 0x14000000, 0x1C000000)]
S = []
for i in range(17):
    S.append(np.concatenate([h.snap() for h in hs])); emu.run(2, None if key == "-" else key)
A = np.array(S)
addrs = np.concatenate([np.array([h.pages[j >> 10] + (j & 0x3FF) * 4 for j in range(len(h.pages) * 1024)]) for h in hs])
ints = A.view(np.int32).astype(np.int64)
d = np.diff(ints, axis=0)
m = ((d > 0).all(0) | (d < 0).all(0)) & (np.abs(d).max(0) < 0x10000)
print("int monotone:", m.sum())
for i in np.nonzero(m)[0][:40]:
    print(f"  {addrs[i]:#x} {ints[0, i]:#x} d={list(d[:6, i])}")
f = A.view(np.float32)
with np.errstate(all="ignore"):
    df = np.diff(f, axis=0)
    mf = np.isfinite(f).all(0) & ((df > 0.05).all(0) | (df < -0.05).all(0)) & (np.abs(df).max(0) < 100) & (np.abs(f[0]) < 1e5)
print("float monotone:", mf.sum())
for i in np.nonzero(mf)[0][:40]:
    print(f"  {addrs[i]:#x} {f[0, i]:.3f} d={[round(float(x), 3) for x in df[:6, i]]}")
