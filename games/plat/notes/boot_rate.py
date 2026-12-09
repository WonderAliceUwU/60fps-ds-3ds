"""From boot with no save: steps per 60 frames through title + new-game intro (A every 40 frames),
with codes.txt applied (arg 'patch') or not. '*' = gate flag set (60) at the end of that second."""
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "../../../tools"))
from ds import Emu
from codes import read_codes
e = Emu("roms/Pokemon Platinum.nds")
if "patch" in sys.argv: e.set_codes(read_codes("games/plat/codes.txt"))
n = [0]
e.on_exec(0x02000DF8, lambda em: n.__setitem__(0, n[0] + 1))
out = []
for s in range(int(sys.argv[1]) // 60):
    n[0] = 0
    e.run(60, inputs=[(f, 3, "A") for f in range(0, 60, 40)] if s > 8 else [])
    out.append(f"{n[0]}{'*' if e.read(0x023DF0F0, 'u8') else ''}")
    if s in (20, 40, 60): e.screenshot(f"out/plat_boot_{s}.png")
print(" ".join(out))
