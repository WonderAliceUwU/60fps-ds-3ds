"""Find candidate position words: change monotonically while holding a direction, stable while idle."""
import sys, array
sys.path.insert(0, "tools")
from ds import Emu
e = Emu("roms/Spider-Man Friend or Foe.nds"); e.load_state(sys.argv[1])
key = sys.argv[2]
def snap():
    return array.array("i", bytes(e.mem.unsigned[0x02000000:0x02400000]))
e.run(30); a = snap(); e.run(30); b = snap()  # idle
e.run(20, [(0, 20, key)]); c = snap(); e.run(20, [(0, 20, key)]); d = snap(); e.run(20, [(0, 20, key)]); f = snap()
out = []
for i in range(len(a)):
    if a[i] == b[i] and c[i] != d[i] != f[i]:
        d1, d2 = d[i] - c[i], f[i] - d[i]
        if (d1 > 0) == (d2 > 0) and 0.5 < d1 / d2 < 2 :
            out.append((0x02000000 + 4 * i, c[i], d1, d2))
for o in out[:40]: print(hex(o[0]), o[1:])
print(len(out))
