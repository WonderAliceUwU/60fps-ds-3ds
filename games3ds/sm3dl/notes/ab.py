"""A/B in a level: per VBlank, Mario X (logic copy and a bone-matrix copy), whether the top screen
changed, and the game step counter 0x425A38 (+1 per logic step).
Usage: ab.py <state> <save> "<script>" [xlogic xbone]
  save: "save" for the original (state from the unpatched route), "refmod" for the ported mod
  (state from route.py refmod _ref). script as nav.py (KEYS:frames, w:frames, S=x,y:frames)."""
import os, sys
sys.path.insert(0, os.path.dirname(__file__))
import sm
st, save, script = sys.argv[1], sys.argv[2], sys.argv[3]
XL = int(sys.argv[4], 16) if len(sys.argv) > 4 else 0x16FA26E4
XB = int(sys.argv[5], 16) if len(sys.argv) > 5 else 0x17066DEC
emu = sm.make_emu(os.path.join(sm.STATES, st + ".st"), save=save)
last, n, new = sm.tophash(emu), 0, 0
c0 = emu.read(0x425A38)
rows = []
for step in script.split():
    k, f = step.rsplit(":", 1)
    if k.startswith("S="):
        emu.stick = tuple(map(float, k[2:].split(","))); k = "w"
    for _ in range(int(f)):
        emu.step(None if k == "w" else k)
        n += 1
        h = sm.tophash(emu); ch = h != last; last = h; new += ch
        rows.append((n, emu.read(XL, "f32"), emu.read(XB, "f32"), int(ch), emu.read(0x425A38) - c0))
    emu.stick = None
for r in rows:
    print("%4d %10.3f %10.3f %d %4d" % r)
print("new images", new, "/", n, "steps", rows[-1][4])
emu.screenshot(f"{sm.OUT}/shots/ab_{st}.png")
