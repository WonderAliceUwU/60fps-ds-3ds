"""Run with the codes exactly as delivered (guarded parts, extras included):
    delivered.py boot   -> steps/60f from power-on through the intro
    delivered.py walk   -> state 4, walk up 50 frames: z displacement and steps"""
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "../../../tools"))
from ds import Emu
from codes import read_groups, split_groups, chunked, load_game
gdir = "games/plat"; g = load_game(gdir)
main, extras = split_groups(read_groups(f"{gdir}/codes.txt"))
parts = chunked([c for _, cs in main for c in cs], g["guard"], g.get("blocks", False)) + [p for _, cs in extras for p in chunked(cs, g["guard"], g.get("blocks", False))]
codes = [c for p in parts for c in p]
e = Emu("roms/Pokemon Platinum.nds")
print(f"guard word now {e.read(0x02000DF8):08X}, {len(parts)} parts")
e.set_codes(codes)
n = [0]; e.on_exec(0x02000DF8, lambda em: n.__setitem__(0, n[0] + 1))
if sys.argv[1] == "boot":
    out = []
    for s in range(40):
        n[0] = 0; e.run(60, inputs=[(f, 3, "A") for f in range(0, 60, 40)] if s > 8 else []); out.append(n[0])
    print(out, f"gate cave {e.read(0x023DF000):08X} site {e.read(0x02000DC4):08X}")
else:
    e.load_state(f"{gdir}/states/4.dst"); e.run(5); z0 = e.read(0x022A1A58, "s32"); n[0] = 0
    e.run(60, inputs=[(0, 50, "UP")])
    print("z moved", z0 - e.read(0x022A1A58, "s32"), "steps", n[0], "(orig 30 fps: 196608 in ~30 steps)")
