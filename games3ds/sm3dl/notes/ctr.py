"""Read u32 counters each VBlank, orig vs patch: ctr.py <state> <orig|variant> <frames> addr..."""
import os, sys
sys.path.insert(0, os.path.dirname(__file__))
import sm, patch60
st, mode, n = sys.argv[1], sys.argv[2], int(sys.argv[3])
addrs = [int(a, 16) for a in sys.argv[4:]]
path = os.path.join(sm.STATES, st + ".st")
emu = sm.make_emu(path) if mode == "orig" else sm.make_patched(patch60.build(mode), path)
v0 = [emu.read(a) for a in addrs]
emu.run(n)
print(mode, [emu.read(a) - b for a, b in zip(addrs, v0)], "after", n)
