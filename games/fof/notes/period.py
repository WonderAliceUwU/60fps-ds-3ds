"""Try task periods: set every 50000 us task (and the default 0x021096B8) to P, measure X and steps."""
import sys
sys.path.insert(0, "tools")
from ds import Emu
P = int(sys.argv[1])
e = Emu("roms/Spider-Man Friend or Foe.nds"); e.load_state("games/fof/states/1.dst")
def tasks():
    t = e.read(0x0210E1C4 + 4); out = []
    while t and len(out) < 200:
        out.append(t); t = e.read(t + 8)
    return out
def poke():
    e.write(0x021096B8, P)
    for t in tasks():
        if e.read(t + 0x18) in (50000, P): e.write(t + 0x18, P)
poke()
X, G = 0x021A24F0, 0x02134294
rows = []
for i in range(8):
    x0, g0 = e.read(X, "s32"), e.read(G)
    for f in range(30):
        poke(); e.step(["RIGHT"] if i >= 2 else [])
    rows.append((e.read(X, "s32") - x0, e.read(G) - g0))
print("ntasks", len(tasks()), "per 30 frames (dx, steps):", rows)
