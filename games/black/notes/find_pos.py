"""Find player position words: snapshot RAM, move, diff. python find_pos.py <state> KEY"""
import os, sys, array
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "../../../tools"))
from ds import Emu
emu = Emu("roms/Pokemon Black.nds")
emu.load_state(sys.argv[1])
key = sys.argv[2]
def snap():
    return [emu.mem.unsigned.read_long(a) for a in range(0x02100000, 0x02400000, 4)]
emu.run(10)
s0 = snap()
emu.run(40, inputs=[(0, 12, key)]); emu.run(30)
s1 = snap()
emu.run(40, inputs=[(0, 12, key)]); emu.run(30)
s2 = snap()
def sg(v): return v - (1 << 32) if v >= 1 << 31 else v
for i, (a, b, c) in enumerate(zip(s0, s1, s2)):
    d1, d2 = sg(b) - sg(a), sg(c) - sg(b)
    if d1 != 0 and d1 == d2 and (abs(d1) in (1, 16, 0x10000, 0x8000, 0x1000) or abs(d1) == 0x10):
        print(hex(0x02100000 + 4 * i), hex(sg(a)), d1)
emu.screenshot("/private/tmp/claude-501/s/297332314519/scratchpad/bw/pos.png")
