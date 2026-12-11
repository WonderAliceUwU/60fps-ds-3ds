"""Find proj::motion frame floats (object+0x14, step +0x20) in spark.st that advance 1.0 per update
with a 12-update loop (the sparkle phases), orig 30 Hz."""
import sys, os
import numpy as np
ROOT = __import__("os").path.abspath(__file__ + "/../../../..")
sys.path[:0] = [ROOT + "/games3ds/tools", ROOT + "/games3ds/oras/notes"]
from emu3ds import Emu3DS
from heap import Heap
emu = Emu3DS(ROOT + "/roms/Pokemon Omega Ruby.3ds"); emu.run(1)
emu.load_state(ROOT + "/games3ds/oras/states/spark.st")
for lo, hi in ((0x08000000, 0x10000000), (0x14000000, 0x1C000000), (0x30000000, 0x38000000)):
    h = Heap(emu, lo, hi)
    if not h.pages:
        continue
    snaps = []
    for _ in range(26):
        emu.step(None)
        snaps.append(h.snap().view(np.float32).copy())
    S = np.array(snaps)
    ok = np.isfinite(S).all(0) & (S >= 0).all(0) & (S < 64).all(0)
    d = np.diff(S, axis=0)
    # changes on every other VBlank by +1 or wraps
    ch = (d != 0).sum(0)
    good = ok & (ch >= 11) & (ch <= 14) & (S.max(0) - S.min(0) >= 5)
    inc = ((np.abs(d - 1) < 1e-4) | (d == 0) | (d < -4)).all(0)
    idx = np.nonzero(good & inc)[0]
    print(hex(lo), len(idx))
    for i in idx[:80]:
        a = h.addr(i)
        print(hex(a), " ".join(f"{v:g}" for v in S[::2, i]))
