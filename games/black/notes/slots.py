"""Map object (MMDL) slots in use and which ones move while KEY is held: finds the player's slot and the
address of its x/z (for test "watch"). python slots.py <state> [KEY] [frames]"""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "../../../tools"))
from ds import Emu
emu = Emu("roms/Pokemon Black.nds"); emu.load_state(sys.argv[1])
key = sys.argv[2] if len(sys.argv) > 2 else "DOWN"; n = int(sys.argv[3]) if len(sys.argv) > 3 else 32
fm = {}
emu.on_exec(0x02188758, lambda e: fm.__setitem__("p", e.regs()["r1"]))
emu.run(4)
sysp = emu.read(fm["p"] + 0x38); base = emu.read(sysp + 0x18)
def snap():
    return {i: (emu.read(base+i*0x100+0x44, 's32'), emu.read(base+i*0x100+0x4C, 's32'))
            for i in range(64) if emu.read(base + i*0x100) & 1}
a = snap(); emu.run(n, inputs=[(0, n, key)]); b = snap()
print(f"fieldmap {fm['p']:08X} MMDL base {base:08X}; in use {sorted(a)}")
for i in sorted(a):
    if i in b and a[i] != b[i]:
        print(f"slot {i}: x {base+i*0x100+0x44:08X} z {base+i*0x100+0x4C:08X} moved "
              f"({(b[i][0]-a[i][0])/65536:+.2f}, {(b[i][1]-a[i][1])/65536:+.2f}) tiles")
