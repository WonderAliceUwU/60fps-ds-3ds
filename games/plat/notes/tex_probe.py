"""Animated map textures: currentFrame of each texture slot over 6 s (state 4). Run: original|patch"""
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "../../../tools"))
from ds import Emu
from codes import read_codes
e = Emu("roms/Pokemon Platinum.nds")
e.load_state(f"games/plat/states/{sys.argv[2] if len(sys.argv) > 2 else 4}.dst")
if sys.argv[1] == "patch": e.set_codes(read_codes("games/plat/codes.txt"))
mgr = []
e.on_exec(0x021D5DEC, lambda em: mgr.append(em.regs()["r0"]) if not mgr else None)
e.run(4); e.on_exec(0x021D5DEC, None)
m = mgr[0]; print(f"mgr {m:08X}  words E0C/E10: {e.read(0x021D5E0C):08X} {e.read(0x021D5E10):08X}")
slots = [m + 8 + i * 0x18 for i in range(16) if e.read(m + 8 + i * 0x18 + 0xC)]
changes = [0] * len(slots); prev = [e.read(s + 0x14, "u16") for s in slots]
for t in range(600):
    e.run(1)
    cur = [e.read(s + 0x14, "u16") for s in slots]
    changes = [c + (a != b) for c, a, b in zip(changes, cur, prev)]; prev = cur
print(f"words now: {e.read(0x021D5E0C):08X} {e.read(0x021D5E10):08X}")
print("frames per texture frame over 600 frames:", " ".join(f"{600 / c:.1f}" if c else "-" for c in changes))
