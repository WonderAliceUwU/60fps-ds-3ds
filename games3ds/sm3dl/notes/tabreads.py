"""Which Mario-table entries (0x3EFAB8..0x3F0000) does an action read? Original game, read watch:
tabreads.py <state|.cst> "<pre-steps>" "<steps>"  -> addr, value (float/int), callers, count.
A .cst saved with the mod is loaded as the original (ab60.load)."""
import os, sys, struct
from collections import defaultdict
sys.path.insert(0, os.path.dirname(__file__))
import sm, ab60

from tabreads_steps import steps

st, pre, script = sys.argv[1:4]
if st.endswith(".cst"):
    emu = sm.make_emu(st, debug=True)
    import build_real, patch60
    sm.apply(emu, sm.orig_words(build_real.words()))
else:
    emu = sm.make_emu(os.path.join(sm.STATES, st + ".st"), debug=True)
for k in steps(emu, pre):
    emu.step(k)
seen = defaultdict(lambda: [0, set()])
emu.watch_add(0x3EFAB8, 0x548, reads=True)
for k in steps(emu, script):
    emu.step(k)
    for kind, sz, v, va, pc, lr in emu.watch_hits():
        if kind == "R":
            seen[va][0] += 1; seen[va][1].add(lr)
emu.watch_clear()
code = open(sm.CODE, "rb").read()
for a in sorted(seen):
    w = struct.unpack_from("<I", code, a - 0x100000)[0]
    f = struct.unpack("<f", struct.pack("<I", w))[0]
    val = f"{f:g}" if 0x30000000 < (w & 0x7FFFFFFF) < 0x50000000 else str(w)
    print(f"{a:X} {val:>10} n={seen[a][0]:4} lr={' '.join(hex(x) for x in sorted(seen[a][1])[:4])}")
