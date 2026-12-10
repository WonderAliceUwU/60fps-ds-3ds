"""While walking, list words in 0x02140000-0x02240000 that change every step by a small constant (anim clocks)."""
TY = __import__("sys").argv[1] if len(__import__("sys").argv) > 1 else "i"
import sys, array
sys.path.insert(0, "tools")
from ds import Emu
e = Emu("roms/Spider-Man Friend or Foe.nds"); e.load_state("games/fof/states/1.dst")
G = 0x02134294
def snap(): return array.array(TY, bytes(e.mem.unsigned[0x02100000:0x023E0000]))
def stepto():
    g = e.read(G)
    while e.read(G) == g: e.step(["RIGHT"])
for _ in range(6): stepto()
ss = []
for _ in range(5): stepto(); ss.append(snap())
for i in range(len(ss[0])):
    d = [ss[k+1][i] - ss[k][i] for k in range(4)]
    if d[0] != 0 and sum(x == d[0] for x in d) >= 3 and 2 < abs(d[0]) < 40000 and d[0] not in (1229, -1229, -2):
        print(hex(0x02100000 + (4 if TY=="i" else 2)*i), ss[0][i], d[0])
