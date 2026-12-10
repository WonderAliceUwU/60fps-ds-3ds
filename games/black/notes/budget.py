"""CPU budget of the field phases, in scanlines (VCOUNT, 263 per frame).
python budget.py <state> [frames] [KEY] [--patch]"""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "../../../tools"))
from ds import Emu
from codes import read_codes
patch = "--patch" in sys.argv
sys.argv = [a for a in sys.argv if a != "--patch"]
emu = Emu("roms/Pokemon Black.nds"); emu.load_state(sys.argv[1])
if patch:
    emu.set_codes(read_codes(os.path.join(os.path.dirname(__file__), "../codes.txt")))
n = int(sys.argv[2]) if len(sys.argv) > 2 else 60
key = sys.argv[3] if len(sys.argv) > 3 else ""
t = {}; res = {"upd": [], "draw": [], "loop": []}
vc = lambda e: e.read(0x04000006, "u16")
def d(a, b): return (b - a) % 263
emu.on_exec(0x02188758, lambda e: t.__setitem__("upd", vc(e)))
emu.on_exec(0x021888BE, lambda e: res["upd"].append(d(t["upd"], vc(e))) if "upd" in t else None)
emu.on_exec(0x02188910, lambda e: t.__setitem__("draw", vc(e)))
emu.on_exec(0x02188984, lambda e: res["draw"].append(d(t["draw"], vc(e))) if "draw" in t else None)
# whole loop body: from after VBlank wait (0x020051A4) to the next wait call (0x020051A0)
emu.on_exec(0x020051A4, lambda e: t.__setitem__("loop", vc(e)))
emu.on_exec(0x020051A0, lambda e: res["loop"].append(d(t["loop"], vc(e))) if "loop" in t else None)
emu.run(n, inputs=[(0, n, key)] if key else [])
for k, v in res.items():
    if v: print(f"{k}: n={len(v)} avg={sum(v)/len(v):.0f} max={max(v)} lines")
