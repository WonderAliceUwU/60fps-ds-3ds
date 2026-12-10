"""Steps per 60 frames from a state, with codes.txt applied (arg 'patch') or not. Presses A every 40 frames.
    rate_trace.py <state> <frames> [patch]"""
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "../../../tools"))
from ds import Emu
from codes import read_codes
e = Emu("roms/Pokemon SoulSilver.nds")
e.load_state(f"games/soulsilver/states/{sys.argv[1]}.dst")
if "patch" in sys.argv: e.set_codes(read_codes("games/soulsilver/codes.txt"))
n = [0]
def hit(em): n[0] += 1
e.on_exec(0x02000E28, hit)
out = []
for s in range(int(sys.argv[2]) // 60):
    n[0] = 0
    e.run(60, inputs=[(f, 3, "A") for f in range(0, 60, 40)])
    out.append(f"{n[0]}{'*' if e.read(0x023DF0F0, 'u8') else ''}")
e.screenshot("out/soulsilver_rate.png")
print(" ".join(out), " (* = flag 60 at end of second)")
