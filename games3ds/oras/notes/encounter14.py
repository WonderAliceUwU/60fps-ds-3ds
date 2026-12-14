"""v1.4 bench: walk back and forth from a field state until a wild battle loads DllBattle (its MOTB
import thunk links to proj::motion Update), then save a state (cheats off).

    .venv/bin/python games3ds/oras/notes/encounter14.py <field state> <out state> [pattern]
pattern: keys per leg, e.g. "LEFT,RIGHT" (default) or "UP,DOWN"; 28 VBlanks per leg.
prefix (optional 4th arg): keys run first, e.g. "UP*140" to walk into the tall grass.
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import emu14  # noqa: E402
import patch60_14 as Q  # noqa: E402

src, out = sys.argv[1], sys.argv[2]
legs = (sys.argv[3] if len(sys.argv) > 3 else "LEFT,RIGHT").split(",")
emu = emu14.new_emu14()
emu.load_state(src)
if len(sys.argv) > 4:
    for part in sys.argv[4].split(","):
        k, n = part.split("*")
        emu.run(int(n), k)
thunk = Q.HOOKS["MOTB"][0]
for i in range(8000):
    emu.step(legs[(i // 28) % len(legs)])
    if emu.host(thunk) and emu.read(thunk - 4) == 0xE51FF004 and emu.read(thunk) == 0x003BFCBC:
        print("battle CRO at VBlank", i + 1, flush=True)
        break
else:
    raise SystemExit("no battle")
emu.run(300)
emu.save_state(out)
print("saved", out)
