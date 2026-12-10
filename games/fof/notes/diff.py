"""Find step counters: words in main RAM that grow by exactly n per N frames."""
import sys, array
sys.path.insert(0, "tools")
from ds import Emu
e = Emu("roms/Spider-Man Friend or Foe.nds")
e.load_state(sys.argv[1])
N = int(sys.argv[2]) if len(sys.argv) > 2 else 60
def snap():
    b = bytes(e.mem.unsigned[0x02000000:0x02400000])
    return array.array("I", b)
s0 = snap(); e.run(N); s1 = snap(); e.run(N); s2 = snap()
from collections import Counter
hits = {}
for i in range(len(s0)):
    d1 = (s1[i] - s0[i]) & 0xFFFFFFFF; d2 = (s2[i] - s1[i]) & 0xFFFFFFFF
    if d1 == d2 and d1 in (N, N // 2, N // 3) and s0[i] < 10**7:
        hits.setdefault(d1, []).append(0x02000000 + 4 * i)
for k, v in hits.items(): print(k, [hex(x) for x in v[:30]], len(v))
