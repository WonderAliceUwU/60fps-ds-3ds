"""Find the jump-hold counter {limit, count, flag}: a u32 that counts 0,1,2,.. per logic step while A is
held after a jump. Usage: findhold.py <state>"""
import os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(__file__))
import sm
emu = sm.make_emu(os.path.join(sm.STATES, sys.argv[1] + ".st"))
pages = []
for p in list(range(0x14000000, 0x18000000, 0x1000)):
    try:
        emu.read_bytes(p, 4); pages.append(p)
    except Exception:
        pass
def snap():
    return np.concatenate([np.frombuffer(emu.read_bytes(p, 0x1000), dtype="<u4") for p in pages])
addr = np.concatenate([np.arange(p, p + 0x1000, 4) for p in pages])
emu.run(11)
S = []
for i in range(6):
    S.append(snap()); emu.run(2, keys="A")
ok = np.ones(len(addr), bool)
for i in range(1, 5):
    ok &= (S[i + 1].astype(np.int64) - S[i]) == 1
ok &= S[5] < 20
for i in np.nonzero(ok)[0][:30]:
    a = addr[i]
    print(hex(a), [int(s[i]) for s in S], "prev word", int(S[0][i - 1]), "next", hex(int(S[5][i + 1])))
