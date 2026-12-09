"""Find zeroed RAM regions (>= 1 KB) common to all given states, also after running into a battle (state 3)."""
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "../../../tools"))
from ds import Emu
e = Emu("roms/Pokemon Platinum.nds")
LO, HI = 0x02200000, 0x02400000
def zero_mask():
    b = bytes(e.mem.unsigned[LO:HI]); return [b[i:i+256] == bytes(256) for i in range(0, len(b), 256)]
masks = []
for n in sys.argv[1:]:
    e.load_state(f"games/plat/states/{n}.dst"); e.run(5); masks.append(zero_mask())
e.load_state("games/plat/states/3.dst")
for f in range(40):
    e.run(40, inputs=[(0, 3, "A")]); masks.append(zero_mask())
m = [all(x) for x in zip(*masks)]
runs, start = [], None
for i, z in enumerate(m + [False]):
    if z and start is None: start = i
    if not z and start is not None:
        if i - start >= 4: runs.append((LO + start*256, (i-start)*256))
        start = None
for a, s in runs[-15:]: print(f"{a:08X} {s:6d} bytes")
