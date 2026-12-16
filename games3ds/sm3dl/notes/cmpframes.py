"""Compare frame dumps orig vs real: per 20 VBlanks the mean diff real[n] vs orig[n] (and vs orig
n-1/n+1, best), plus a montage (orig over real) at chosen VBlanks.
cmpframes.py <orig.npy> <real.npy> <out.png> [n1,n2,..] [y0:y1,x0:x1 crop]"""
import sys
import numpy as np
from PIL import Image
o, r = np.load(sys.argv[1]).astype(float), np.load(sys.argv[2]).astype(float)
n = min(len(o), len(r))
crop = (slice(None), slice(None))
if len(sys.argv) > 5:
    ys, xs = sys.argv[5].split(",")
    crop = tuple(slice(*map(int, p.split(":"))) for p in (ys, xs))
line = []
for i in range(0, n, 20):
    best = min(np.abs(r[i][crop] - o[j][crop]).mean() for j in range(max(0, i - 2), min(n, i + 3)))
    line.append(f"{i}:{best:.1f}")
print("best diff (+-2 VBlanks):", " ".join(line))
pick = [int(x) for x in sys.argv[4].split(",")] if len(sys.argv) > 4 else [n // 4, n // 2, 3 * n // 4, n - 1]
cols = [np.concatenate([o[i][crop], np.full((4, o[i][crop].shape[1]), 255), r[i][crop]], axis=0) for i in pick]
img = np.concatenate([np.concatenate([c, np.full((c.shape[0], 4), 255)], axis=1) for c in cols], axis=1)
Image.fromarray(img.astype(np.uint8)).save(sys.argv[3])
