"""Find floats that advance by a constant per logic step (2 VBlanks) while walking (anim frames,
timers): findframe.py <state> [lo hi]. Prints the per-step increment histogram and examples."""
import os, sys
from collections import Counter
import numpy as np
sys.path.insert(0, os.path.dirname(__file__))
import sm
emu = sm.make_emu(os.path.join(sm.STATES, sys.argv[1] + ".st"))
pages = []
for p in range(0x14000000, 0x18000000, 0x1000):
    try:
        emu.read_bytes(p, 4); pages.append(p)
    except Exception:
        pass
def snap():
    return np.concatenate([np.frombuffer(emu.read_bytes(p, 0x1000), dtype="<f4") for p in pages])
addr = np.concatenate([np.arange(p, p + 0x1000, 4) for p in pages])
emu.stick = (1.0, 0.0); emu.run(41)
S = []
for _ in range(5):
    S.append(snap()); emu.run(2)
with np.errstate(all="ignore"):
    d = [S[i + 1] - S[i] for i in range(4)]
    ok = np.isfinite(S[0]) & (np.abs(S[0]) < 1000) & (d[0] > 0.01)
    for k in (1, 2, 3):
        ok &= np.abs(d[k] - d[0]) < 1e-4
idx = np.nonzero(ok)[0]
h = Counter(np.round(d[0][idx], 4))
print(len(idx), "candidates; increments:", h.most_common(15))
for v in (0.5, 1.0, 2.0):
    ex = [hex(addr[i]) for i in idx if abs(d[0][i] - v) < 1e-4][:8]
    print(v, ex)
