"""Auto-explore: each segment tries 8 directions (+jump) and keeps the one reaching the least visited
place; stops when an extra actor (enemy) runs physics. nav.py from_state segments out_state [player]"""
import sys, math
sys.path.insert(0, "tools")
from ds import Emu
e = Emu("roms/Spider-Man Friend or Foe.nds")
src, nseg, dst = sys.argv[1], int(sys.argv[2]), sys.argv[3]
P = int(sys.argv[4], 16) if len(sys.argv) > 4 else 0x02183780
DIRS = ["UP", "DOWN", "LEFT", "RIGHT", "UP+LEFT", "UP+RIGHT", "DOWN+LEFT", "DOWN+RIGHT"]
pos = lambda: (e.read(P + 0x2C, "s32") >> 12, e.read(P + 0x34, "s32") >> 12)
e.load_state(src); visited = [pos()]
objs = set(); e.on_exec(0x02014100, lambda em: objs.add(em.regs()["r0"]))
base = None
for seg in range(nseg):
    e.save_state("out/fof/st/_nav.dst"); best = None
    for d in DIRS:
        e.load_state("out/fof/st/_nav.dst")
        e.run(120, [(0, 120, d), (30, 10, "B")])
        p = pos(); score = min(math.dist(p, v) for v in visited)
        if best is None or score > best[0]: best = (score, d)
    e.load_state("out/fof/st/_nav.dst"); objs.clear()
    e.run(120, [(0, 120, best[1]), (30, 10, "B")])
    visited.append(pos())
    if base is None: base = len(objs)
    print(seg, best[1], pos(), len(objs), flush=True)
    if len(objs) > base: print("new actors:", [hex(o) for o in objs]); break
e.save_state(dst)
