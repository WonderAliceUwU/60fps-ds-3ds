"""Find floats that are ~0 idle and ~V while walking right steadily: findvel.py <state> <V> [tol]"""
import os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(__file__))
import sm
emu = sm.make_emu(os.path.join(sm.STATES, sys.argv[1] + ".st"))
V, tol = float(sys.argv[2]), float(sys.argv[3]) if len(sys.argv) > 3 else 0.5
pages = []
for p in range(0x14000000, 0x18000000, 0x1000):
    try:
        emu.read_bytes(p, 4); pages.append(p)
    except Exception:
        pass
def snap():
    return np.concatenate([np.frombuffer(emu.read_bytes(p, 0x1000), dtype="<f4") for p in pages])
addr = np.concatenate([np.arange(p, p + 0x1000, 4) for p in pages])
emu.run(10); I = snap()
emu.stick = (1.0, 0.0); emu.run(40)
W = []
for _ in range(3):
    W.append(snap()); emu.run(7)
with np.errstate(all="ignore"):
    ok = (np.abs(I) < 1e-3)
    for w in W:
        ok &= np.abs(np.abs(w) - V) < tol
for i in np.nonzero(ok)[0][:60]:
    print(hex(addr[i]), I[i], [w[i] for w in W])
