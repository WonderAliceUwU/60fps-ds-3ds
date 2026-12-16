"""Find Mario's position floats: candidates that stay still while idle and move steadily while
walking right. Usage: findpos.py <state> [lo hi] (default heap 0x14000000..0x18000000)"""
import os, sys, struct
import numpy as np
sys.path.insert(0, os.path.dirname(__file__))
import sm
emu = sm.make_emu(os.path.join(sm.STATES, sys.argv[1] + ".st"))
lo, hi = (int(sys.argv[2], 16), int(sys.argv[3], 16)) if len(sys.argv) > 3 else (0x14000000, 0x18000000)
pages = []
for p in range(lo, hi, 0x1000):
    try:
        emu.read_bytes(p, 4); pages.append(p)
    except Exception:
        pass
def snap():
    return np.concatenate([np.frombuffer(emu.read_bytes(p, 0x1000), dtype="<f4") for p in pages])
addr = np.concatenate([np.arange(p, p + 0x1000, 4) for p in pages])
emu.run(10)
I = [snap()]
for _ in range(2):
    emu.run(10); I.append(snap())
emu.stick = (1.0, 0.0)
emu.run(30)
W = [snap()]
for _ in range(3):
    emu.run(10); W.append(snap())
emu.stick = None
emu.run(30)
E = [snap()]
emu.run(10); E.append(snap())
with np.errstate(all="ignore"):
    ok = np.all([np.isfinite(x) for x in I + W + E], axis=0)
    ok &= (I[0] == I[1]) & (I[1] == I[2]) & (E[0] == E[1]) & (np.abs(I[0]) < 1e5) & (np.abs(I[0]) > 1e-3)
    d = [W[i + 1] - W[i] for i in range(3)]
    ok &= (np.abs(d[0]) > 3) & (np.abs(d[0]) < 500)
    for k in (1, 2):
        ok &= np.abs(d[k] - d[0]) < 0.1 * np.abs(d[0])
    ok &= np.abs(E[0] - W[3]) > 0
idx = np.nonzero(ok)[0]
print(len(pages), "pages,", len(idx), "candidates")
for i in idx[:60]:
    print(hex(addr[i]), I[0][i], W[0][i], W[3][i], E[1][i])
