"""Compare two cut.py --npy runs: for each frame of B, the frame of A whose top screen matches best (+-W).
    .venv/bin/python games3ds/ie123/notes/cutcmp.py <tagA> <tagB> [from] [to] [step] [W]"""
import os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ie import OUT  # noqa: E402
a = np.load(os.path.join(OUT, "cut", sys.argv[1] + ".npy")).astype(np.int16)
b = np.load(os.path.join(OUT, "cut", sys.argv[2] + ".npy")).astype(np.int16)
lo, hi, st, W = (int(x) for x in (sys.argv[3:7] + ["1", str(len(b)), "5", "40"][len(sys.argv[3:7]):]))
for f in range(lo, min(hi, len(b)) + 1, st):
    x = b[f - 1]
    cand = range(max(1, f - W), min(len(a), f + W) + 1)
    d = {k: np.abs(a[k - 1] - x).mean() for k in cand}
    k = min(d, key=d.get)
    print(f"{f:5d} -> A {k:5d} ({k - f:+d}) diff {d[k]:5.1f}  same {d.get(f, -1):5.1f}")
