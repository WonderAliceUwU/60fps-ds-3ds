"""Track an actor's state member-fn pointers (+0xA8, +0xC0) changes, orig vs patch. states.py state obj 'sched' frames"""
import sys
sys.path.insert(0, "tools")
from ds import Emu
from codes import read_codes
e = Emu("roms/Spider-Man Friend or Foe.nds")
st, O, sched, n = sys.argv[1], int(sys.argv[2], 16), eval(sys.argv[3]), int(sys.argv[4])
G = 0x02134294
for lab in ("orig", "patch"):
    e.load_state(st); e.set_codes(read_codes("games/fof/codes.txt") if lab == "patch" else [])
    g0 = e.read(G); last = None; out = []
    for f in range(n):
        e.step([k for s, d, k in sched if s <= f < s + d])
        cur = (e.read(O + 0xA8), e.read(O + 0xC0))
        if cur != last:
            out.append(f"f{f}/g{e.read(G)-g0}:{cur[0]:X},{cur[1]:X}"); last = cur
    print(lab, " ".join(out))
