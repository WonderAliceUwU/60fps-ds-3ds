"""Frames at which the field logic step (and the main loop) runs, for one mode.
python steptimes.py <state> "<script>" original|patch <out.txt>"""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "../../../tools"))
from ds import Emu
from codes import read_codes
st, script, mode, out = sys.argv[1:5]
emu = Emu("roms/Pokemon Black.nds"); emu.load_state(st)
if mode == "patch":
    emu.set_codes(read_codes(os.path.join(os.path.dirname(__file__), "../codes.txt")))
ev = []
def u(e):
    sysp = e.read(e.regs()["r1"] + 0x38); b = e.read(sysp + 0x18)
    ps = [(i, e.read(b+i*0x100+0x44,'s32')>>12, e.read(b+i*0x100+0x4C,'s32')>>12) for i in range(16) if e.read(b+i*0x100) & 1]
    ev.append(f"{e.frame} U {ps} keys={e.read(0x04000130,'u16'):03X}")
emu.on_exec(0x02188758, u)
emu.on_exec(0x020051A0, lambda e: ev.append(f"{e.frame} W {e.read(0x04000006,'u16')}"))
emu.on_exec(0x0203CF5C, lambda e: ev.append(f"{e.frame} M"))
for item in script.split():
    if item.isdigit():
        emu.run(int(item))
    elif ":" in item:
        k, n = item.split(":"); emu.run(int(n), inputs=[(0, int(n), k)])
    else:
        k, m = (item.split("x") + ["1"])[:2]
        for _ in range(int(m)):
            emu.run(26, inputs=[(0, 6, k)])
open(out, "w").write("\n".join(ev))
