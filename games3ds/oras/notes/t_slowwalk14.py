"""v1.4 slow walk (circle pad tilted left): t_slowwalk14.py <orig|patch> <stick x> [frames]
Same as t_slowwalk.py on field14.st with patch60_14 (ab14.apply14) + forced 60 Hz."""
import sys
ROOT = __import__("os").path.abspath(__file__ + "/../../../..")
sys.path[:0] = [ROOT + "/games3ds/tools", ROOT + "/games3ds/oras/notes"]
from emu14 import new_emu14
mode, sx = sys.argv[1], float(sys.argv[2])
n = int(sys.argv[3]) if len(sys.argv) > 3 else 120
emu = new_emu14(); emu.run(1)
emu.load_state(ROOT + "/games3ds/oras/states/field14.st")
if mode == "patch":
    from ab14 import apply14
    apply14(emu)
X, ANIM = 0x0824A864, 0x08299568
rows = []
for f in range(n):
    if mode != "orig":
        emu.write(0x08C690A1, 0, 1)
    emu.stick = (-sx, 0.0)
    emu.step(None)
    rows.append((emu.read(X, "f32"), emu.read(ANIM, "f32"), emu.read(ANIM + 8, "f32")))
h = n // 2
an, prev = 0.0, rows[h][1]
for x, a, e in rows[h + 1:]:
    an += (a - prev) % e if e > 1 else 0
    prev = a
print(f"{mode} stick {sx}: X/VBlank {(rows[-1][0] - rows[h][0]) / (n - 1 - h):.4f}  "
      f"anim/VBlank {an / (n - 1 - h):.4f}  loop end {rows[-1][2]:g}")
