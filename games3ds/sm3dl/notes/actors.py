"""List pose keepers (vtable 0x3D6E94 and neighbours): address, trans, velocity.
Usage: actors.py <state> [frames-to-run-before]"""
import os, sys, struct
import numpy as np
sys.path.insert(0, os.path.dirname(__file__))
import sm
emu = sm.make_emu(os.path.join(sm.STATES, sys.argv[1] + ".st"))
if len(sys.argv) > 2:
    emu.run(int(sys.argv[2]))
VT = {0x3D6E94}
pages = list(range(0x14000000, 0x17CAE000, 0x1000))
for p in pages:
    w = np.frombuffer(emu.read_bytes(p, 0x1000), dtype="<u4")
    for j in np.nonzero(np.isin(w, list(VT)))[0]:
        a = int(p + 4 * j)
        t = struct.unpack("<3f", emu.read_bytes(a + 4, 12))
        v = struct.unpack("<3f", emu.read_bytes(a + 0x28, 12))
        print(hex(a), " ".join(f"{x:9.1f}" for x in t), "| v", " ".join(f"{x:7.2f}" for x in v))
