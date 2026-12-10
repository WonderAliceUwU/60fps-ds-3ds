"""Frame-rate mode and step rate. python rate_probe.py <state> [frames] [codes]
Prints per 60 frames: runs of the game-system main 0x0203CF5C and the mode byte (ret of 0x0203D5D4)."""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "../../../tools"))
from ds import Emu
from codes import read_codes
emu = Emu("roms/Pokemon Black.nds")
emu.load_state(sys.argv[1])
n = int(sys.argv[2]) if len(sys.argv) > 2 else 120
if len(sys.argv) > 3:
    emu.set_codes(read_codes(sys.argv[3]))
cnt = [0]; modes = set()
emu.on_exec(0x0203CF5C, lambda e: cnt.__setitem__(0, cnt[0] + 1))
emu.on_exec(0x0203D5E8, lambda e: modes.add(e.regs()["r0"]))
for s in range(n // 60):
    cnt[0] = 0; modes.clear()
    emu.run(60)
    print(f"sec {s}: main runs {cnt[0]}, mode {sorted(modes)}")
