"""Slow walk (circle pad tilted a little): t_slowwalk.py <orig|patch> <stick x> [frames]
Per VBlank from field.st: player X and the walk anim frame/loop end (nw::anim 0x08299568, +8 end);
prints X speed per VBlank and anim frames per VBlank while moving."""
import sys
ROOT = __import__("os").path.abspath(__file__ + "/../../../..")
sys.path[:0] = [ROOT + "/games3ds/tools", ROOT + "/games3ds/oras/notes"]
from emu3ds import Emu3DS
mode, sx = sys.argv[1], float(sys.argv[2])
n = int(sys.argv[3]) if len(sys.argv) > 3 else 120
emu = Emu3DS(ROOT + "/roms/Pokemon Omega Ruby.3ds"); emu.run(1)
emu.load_state(ROOT + "/games3ds/oras/states/field.st")
if mode == "patch":
    from patch60 import apply
    apply(emu)
X, ANIM = 0x0824A864, 0x08299568
rows = []
for f in range(n):
    if mode != "orig":
        emu.write(0x08C650C1, 0, 1)
    emu.stick = (sx, 0.0)
    emu.step(None)
    rows.append((emu.read(X, "f32"), emu.read(ANIM, "f32"), emu.read(ANIM + 8, "f32"), emu.read(ANIM + 0xC, "f32")))
h = n // 2
x0, x1 = rows[h][0], rows[-1][0]
an, prev = 0.0, rows[h][1]
for x, a, e, s in rows[h + 1:]:
    an += (a - prev) % e if e > 1 else 0
    prev = a
print(f"{mode} stick {sx}: X/VBlank {(x1 - x0) / (n - 1 - h):.4f}  anim/VBlank {an / (n - 1 - h):.4f}  "
      f"loop end {rows[-1][2]:g} step {rows[-1][3]:g}")
print("  last anim frames:", " ".join(f"{r[1]:.2f}" for r in rows[-16:]))
