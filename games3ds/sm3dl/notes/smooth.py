"""Per-VBlank horizontal image motion of the top screen (camera scroll) while walking right.
A real 60 fps shows a roughly even shift every VBlank; a 30 fps one alternates 0 / full step.
Usage: smooth.py <state> <save> [vblanks]"""
import os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(__file__))
import sm
st, save = sys.argv[1], sys.argv[2]
n = int(sys.argv[3]) if len(sys.argv) > 3 else 60
emu = sm.make_emu(os.path.join(sm.STATES, st + ".st"), save=save)
def top():
    data, w, h, pitch = emu.fb
    a = np.frombuffer(bytes(sm.screens(emu)[0]), dtype=np.uint8).reshape(h // 2, pitch)[:, :w * 4]
    return a.reshape(h // 2, w, 4)[..., :3].astype(np.float32).mean(axis=2)
emu.stick = (1.0, 0.0)
emu.run(40)
prev = top()
shifts = []
for i in range(n):
    emu.step(None)
    cur = top()
    band_p, band_c = prev[30:110, 40:360], cur[30:110, 40:360]
    best = min(range(-12, 13), key=lambda s: np.abs(np.roll(band_c, s, axis=1)[:, 15:-15] - band_p[:, 15:-15]).mean())
    err0 = np.abs(band_c - band_p).mean()
    shifts.append((best, err0))
    prev = cur
print(st, save, "shift px per VBlank:", " ".join(str(s) for s, _ in shifts))
print("mean abs diff per VBlank:", " ".join(f"{e:.1f}" for _, e in shifts[:30]))
