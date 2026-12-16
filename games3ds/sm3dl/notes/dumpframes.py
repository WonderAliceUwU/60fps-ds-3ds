"""Dump N top-screen frames (grayscale) while walking right: dumpframes.py <state> <save> <n> <out.npy>"""
import os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(__file__))
import sm
st, save, n, out = sys.argv[1], sys.argv[2], int(sys.argv[3]), sys.argv[4]
emu = sm.make_emu(os.path.join(sm.STATES, st + ".st"), save=save)
emu.stick = (1.0, 0.0)
emu.run(40)
fr = []
for i in range(n):
    emu.step(None)
    data, w, h, pitch = emu.fb
    a = np.frombuffer(bytes(sm.screens(emu)[0]), dtype=np.uint8).reshape(h // 2, pitch)[:, :w * 4]
    fr.append(a.reshape(h // 2, w, 4)[..., :3].mean(axis=2).astype(np.uint8))
np.save(out, np.array(fr))
