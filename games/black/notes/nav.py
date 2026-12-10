"""Like drive.py, but prints the player's tile (x, z) after every script item. Helps navigate states.
python nav.py <from state> <to state|-> "<script>" [shot.png]   (script syntax: drive.py)"""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "../../../tools"))
from ds import Emu
src, dst, script = sys.argv[1:4]
shot = sys.argv[4] if len(sys.argv) > 4 else None
emu = Emu("roms/Pokemon Black.nds"); emu.load_state(src)
fm = {}
emu.on_exec(0x02188758, lambda e: fm.__setitem__("p", e.regs()["r1"]))
def pos():
    if "p" not in fm: return "?"
    b = emu.read(emu.read(fm["p"] + 0x38) + 0x18)
    return f"({emu.read(b+0x44,'s32')/65536:.1f},{emu.read(b+0x4C,'s32')/65536:.1f})"
def hold(k, n):
    for _ in range(n): emu.step(k.split("+") if k else [])
out = []
for item in script.split():
    if item.isdigit(): hold("", int(item))
    elif item.startswith("touch:"):
        x, y = map(int, item[6:].split(",")); emu.e.input.touch_set_pos(x, y); hold("", 6)
        emu.e.input.touch_release(); hold("", 20)
    elif ":" in item:
        k, n = item.split(":"); hold(k, int(n))
    else:
        k, m = (item.rsplit("x", 1) if "x" in item and item.rsplit("x", 1)[1].isdigit() else (item, "1"))
        for _ in range(int(m)): hold(k, 6); hold("", 20)
    out.append(f"{item}->{pos()}")
print(" ".join(out))
if dst != "-": emu.save_state(dst)
if shot: emu.screenshot(shot)
