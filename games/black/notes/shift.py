"""Vertical/horizontal scroll per frame from a folder of top-screen PNGs (best-matching integer shift).
python shift.py <dir> [axis y|x]"""
import os, sys
import numpy as np
from PIL import Image
d = sys.argv[1]; ax = sys.argv[2] if len(sys.argv) > 2 else "y"
fs = sorted(f for f in os.listdir(d) if f.endswith(".png"))
ims = [np.asarray(Image.open(os.path.join(d, f)).convert("L"), dtype=np.int32) for f in fs]
out = []
for a, b in zip(ims, ims[1:]):
    best = None
    for s in range(-6, 7):
        if ax == "y":
            A = a[20 + max(s, 0):170 + min(s, 0), :] if False else a[30:160, 20:236]
            B = b[30 - s:160 - s, 20:236]
        else:
            A = a[30:160, 30:226]; B = b[30:160, 30 - s:226 - s]
        e = np.abs(A - B).mean()
        if best is None or e < best[0]: best = (e, s)
    out.append(best[1])
print(" ".join(str(x) for x in out))
