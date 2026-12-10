"""Find words in an object that only decrease over a run (HP candidates). hpfind.py state obj 'sched' frames"""
import sys
sys.path.insert(0, "tools")
from ds import Emu
e = Emu("roms/Spider-Man Friend or Foe.nds"); e.load_state(sys.argv[1])
O = int(sys.argv[2], 16); sched = eval(sys.argv[3]); n = int(sys.argv[4])
rd = lambda: [e.read(O + 4 * i, "s32") for i in range(0x300)]
hist = [rd()]
for f in range(n):
    e.step([k for s, d, k in sched if s <= f < s + d])
    if f % 10 == 9: hist.append(rd())
for i in range(0x300):
    vs = [h[i] for h in hist]
    ch = sum(1 for a, b in zip(vs, vs[1:]) if a != b)
    if 1 <= ch <= 12 and all(b <= a for a, b in zip(vs, vs[1:])):
        print(f"+{4*i:03X} {vs[0]} -> {vs[-1]} changes {ch}")
