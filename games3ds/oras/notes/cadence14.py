"""Judder check: from a t_event14.py recording (both screens, one image per VBlank), the mean
top-screen change between consecutive VBlanks, split into even and odd VBlanks, per 100 VBlanks.
Real 60 = both about equal; the original 30 Hz = all change on one parity; a mix (things at 30
inside a 60 image) = one parity clearly bigger, which looks like stutter with the FPS counter at 60.
"clip" is the same ratio with one-VBlank spikes (scene cuts, flashes) clipped to 3x the segment's
median, and "held" counts VBlanks with almost no change between two moving ones (a 30 Hz hold);
in quiet segments (mean change < 0.5) the ratios are noise.

    .venv/bin/python games3ds/oras/notes/cadence14.py <tag> [orig|patch]
"""
import os
import sys

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
tag, mode = sys.argv[1], (sys.argv[2] if len(sys.argv) > 2 else "patch")
p = np.load(os.path.join(ROOT, "out", "oras14", f"ev_{tag}_{mode}.npy")).astype(np.int16)
top = p[:, :p.shape[1] // 2, :]
d = np.abs(np.diff(top, axis=0)).mean(axis=(1, 2))
for a in range(0, len(d), 100):
    seg = d[a:a + 100]
    ev, od = seg[0::2].mean(), seg[1::2].mean()
    c = np.minimum(seg, 3 * np.median(seg) + 1e-3)
    cev, cod = c[0::2].mean(), c[1::2].mean()
    held = sum(1 for i in range(a + 1, min(a + 100, len(d) - 1))
               if min(d[i - 1], d[i + 1]) > 1.0 and d[i] < 0.2 * min(d[i - 1], d[i + 1]))
    print(f"{a:5d}-{a + 100:5d}: even {ev:6.3f} odd {od:6.3f} ratio {min(ev, od) / max(ev, od, 1e-6):.2f}"
          f"  clip {min(cev, cod) / max(cev, cod, 1e-6):.2f}  held {held:2d}")
