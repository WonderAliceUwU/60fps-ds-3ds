"""Live match: for each VBlank, which part of the bottom screen changed (bounding box) and whether the
swap counter moved. Tells whether the pitch really redraws at 60 or only a small 2D element does."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from ie import make_emu  # noqa: E402

def bottom(emu):
    data, w, h, pitch = emu.fb
    a = np.frombuffer(data, dtype=np.uint8).reshape(h, pitch)[h // 2:, :w * 4]
    return a.reshape(h // 2, w, 4)[:, :, :3].copy()

emu = make_emu(sys.argv[1]); n = int(sys.argv[2])
for f in range(int(sys.argv[3]) if len(sys.argv) > 3 else 0):
    emu.touch = (50, 220) if (f + 1) % 90 < 6 else None; emu.step(None)
emu.touch = None
prev = bottom(emu); c0 = emu.read(0x2B3B00)
for f in range(n):
    emu.step(None); cur = bottom(emu); c = emu.read(0x2B3B00)
    d = np.any(cur != prev, axis=2); ys, xs = np.nonzero(d)
    box = f"x{xs.min()}-{xs.max()} y{ys.min()}-{ys.max()} px{d.sum()}" if d.any() else "-"
    print(f"{f:3d} swap+{c - c0} {box}"); prev, c0 = cur, c
