"""window.py orig|patch <state> <a> <b> <c> <min>: heap words that change >= min times in VBlanks [a,b) and never in [b,c]; prints their values per VBlank (find the counter of one phase)."""
import os, sys
import numpy as np
ROOT = __import__("os").path.abspath(__file__ + "/../../../..")
sys.path[:0] = [ROOT + "/games3ds/tools", ROOT + "/games3ds/oras/notes"]
from emu3ds import Emu3DS
from heap import Heap
mode, st, a, b, c = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4]), int(sys.argv[5])
mn = int(sys.argv[6])
emu = Emu3DS(ROOT + "/roms/Pokemon Omega Ruby.3ds")
emu.run(1); emu.load_state(st)
if mode == "patch":
    from patch60 import apply; apply(emu)
h = Heap(emu)
prev = None; n1 = n2 = None; vals = []
for f in range(1, c + 1):
    if mode != "orig": emu.write(0x08C650C1, 0, 1)
    emu.step(None)
    cur = h.snap().copy()
    if f >= a - 1:
        if prev is not None:
            ch = cur != prev
            if f < b:
                n1 = ch.astype(np.int32) if n1 is None else n1 + ch
                vals.append(cur)
            else:
                n2 = ch.astype(np.int32) if n2 is None else n2 + ch
        prev = cur
V = np.array(vals)
for i in np.nonzero((n1 >= mn) & (n2 == 0))[0]:
    ad = h.addr(int(i))
    print(f"{ad:08X} n1 {n1[i]}", " ".join(f"{v:x}" for v in V[:, i]))
