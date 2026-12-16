"""Find an actor's velocity: 3 floats equal to its per-step position change.
findvel3.py <state|.cst> <pos-addr> <pre-vblanks> [patched]"""
import os, sys, struct
import numpy as np
sys.path.insert(0, os.path.dirname(__file__))
import sm, ab60
st, pos, pre = sys.argv[1], int(sys.argv[2], 16), int(sys.argv[3])
emu = ab60.load(st, len(sys.argv) > 4)
emu.run(pre)
LO, HI = 0x14000000, 0x17CAE000
p0 = np.array(struct.unpack("<3f", emu.read_bytes(pos, 12)))
emu.run(2 if len(sys.argv) <= 4 else 1)
p1 = np.array(struct.unpack("<3f", emu.read_bytes(pos, 12)))
d = p1 - p0
A = np.frombuffer(b"".join(emu.read_bytes(p, 0x1000) for p in range(LO, HI, 0x1000)), "<f4").astype(float)
with np.errstate(all="ignore"):
    ok = (np.abs(A[:-2] - d[0]) < 0.02) & (np.abs(A[1:-1] - d[1]) < 0.02) & (np.abs(A[2:] - d[2]) < 0.02)
print("dpos", d)
for i in np.nonzero(ok)[0][:10]:
    print(hex(LO + 4 * int(i)), A[i:i + 3])
