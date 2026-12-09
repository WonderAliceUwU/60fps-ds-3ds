"""Calls and frame deltas of Easy3DAnim_Update / Simple3D_UpdateAnim / Easy3DAnim_UpdateLooped over 4 s
of walking in state 4 (state given as arg 2). Run: original|patch [state]"""
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "../../../tools"))
from ds import Emu
from codes import read_codes
e = Emu("roms/Pokemon Platinum.nds")
e.load_state(f"games/plat/states/{sys.argv[2] if len(sys.argv) > 2 else 4}.dst")
if sys.argv[1] == "patch": e.set_codes(read_codes("games/plat/codes.txt"))
seen = {}
def mk(name, after):
    def f(em): seen.setdefault(name, []).append(em.regs()["r1"])
    return f
# delta after the halving: Easy3D at 0x0201720C, Simple3D at 0x02073AC8, looped at 0x020171D2
for name, a in (("easy3d", 0x0201720C), ("simple3d", 0x02073AC8), ("looped", 0x020171D2)):
    e.on_exec(a, mk(name, a))
e.run(240, inputs=[(10, 100, "UP"), (120, 100, "LEFT")])
for k, v in seen.items(): print(k, len(v), "calls, deltas", sorted({hex(x) for x in v}))
e.screenshot(f"out/plat_a3_{sys.argv[1]}.png")
