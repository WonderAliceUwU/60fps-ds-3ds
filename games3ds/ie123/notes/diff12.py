"""Find words that are constant A during normal play and constant B during a cutscene.

    .venv/bin/python games3ds/ie123/notes/diff12.py <normal_state> <skip> <cut_state> <skip>
"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from ie import make_emu  # noqa: E402
from heap import Heap  # noqa: E402
REG = [(0x00299000, 0x00420000), (0x08000000, 0x10000000), (0x14000000, 0x1C000000)]

def snaps(st, skip, k=8):
    emu = make_emu(st)
    for i in range(skip):
        emu.touch = (50, 220) if i % 90 < 6 else None
        emu.step(None)
    emu.touch = None
    hs = [Heap(emu, lo, hi) for lo, hi in REG]
    out = []
    for _ in range(k):
        out.append(np.concatenate([h.snap() for h in hs])); emu.step(None)
    addrs = np.concatenate([np.array([h.addr(i) for i in range(len(h.pages) * 1024)], dtype=np.uint64) for h in hs])
    emu.close()
    return np.array(out), addrs

if __name__ == "__main__":
    if sys.argv[1] == "dump":
        a, ad = snaps(sys.argv[2], int(sys.argv[3]))
        np.savez(sys.argv[4], a=a, ad=ad)
    else:
        A = np.load(sys.argv[2]); B = np.load(sys.argv[3])
        n = min(len(A["ad"]), len(B["ad"]))
        assert (A["ad"][:n] == B["ad"][:n]).all(), "page layout differs"
        a, b = A["a"][:, :n], B["a"][:, :n]
        ca = (a == a[0]).all(0); cb = (b == b[0]).all(0)
        for lo, hi in ((1, 2), (2, 1), (0, 1), (1, 0)):
            m = ca & cb & (a[0] == lo) & (b[0] == hi)
            print(f"{lo}->{hi}:", " ".join(hex(int(x)) for x in A["ad"][:n][m][:40]), f"({m.sum()})")
