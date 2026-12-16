"""Dump top-screen frames (gray uint8) for orig or real-60 from a state:
frames60.py <state> <orig|real> (a *_r2 state = real, table already in) "<steps>" <out.npy> [from-vblank]"""
import os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(__file__))
import sm, patch60, real60
st, mode, script, out = sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4]
start = int(sys.argv[5]) if len(sys.argv) > 5 else 0
path = os.path.join(sm.STATES, st + ".st")
if mode == "orig":
    emu = sm.make_emu(path)
else:
    emu = sm.make_patched(patch60.build(os.environ.get("VAR", "real")), path)
    if not st.endswith("_r2"):       # *_r2 states were entered with the table already scaled
        real60.apply_table(emu)
fr, n = [], 0
for step in script.split():
    k, f = step.rsplit(":", 1)
    if k.startswith("S="):
        st_, _, keys_ = k[2:].partition("+")
        emu.stick = tuple(map(float, st_.split(","))); k = keys_ or "w"
    for _ in range(int(f)):
        emu.step(None if k == "w" else k); n += 1
        if n >= start:
            data, w, h, pitch = emu.fb
            a = np.frombuffer(bytes(sm.screens(emu)[0]), dtype=np.uint8).reshape(h // 2, pitch)[:, :w * 4]
            fr.append(a.reshape(h // 2, w, 4)[..., :3].mean(axis=2).astype(np.uint8))
    emu.stick = None
np.save(out, np.array(fr))
