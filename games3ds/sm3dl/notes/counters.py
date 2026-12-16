"""Find u32 counters in code data/bss that grow by a fixed step per VBlank.
Usage: counters.py <state> [lo hi]   (default range: data+bss 0x3E1000..0x440000)"""
import os, sys, struct
sys.path.insert(0, os.path.dirname(__file__))
import sm
emu = sm.make_emu(os.path.join(sm.STATES, sys.argv[1] + ".st"))
lo, hi = (int(sys.argv[2], 16), int(sys.argv[3], 16)) if len(sys.argv) > 3 else (0x3E1000, 0x440000)
def snap():
    out = {}
    for p in range(lo, hi, 0x1000):
        try:
            out[p] = emu.read_bytes(p, 0x1000)
        except Exception:
            pass
    return out
snaps = []
for i in range(9):
    snaps.append(snap()); emu.run(1)
for p in snaps[0]:
    if any(p not in s for s in snaps):
        continue
    vs = [struct.unpack("<1024I", s[p]) for s in snaps]
    for j in range(1024):
        seq = [v[j] for v in vs]
        d = [(b - a) & 0xFFFFFFFF for a, b in zip(seq, seq[1:])]
        if all(x == 0 for x in d) or seq[0] > 0x10000000:
            continue
        if len(set(d)) <= 2 and max(d) <= 4:
            print(hex(p + 4 * j), seq[0], d)
