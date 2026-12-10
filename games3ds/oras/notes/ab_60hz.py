"""A/B: original (30 Hz) vs engine forced to 60 Hz (flag [0x08C650C1] = 0 every VBlank, like
Reshiban's code) from the same state and inputs. Prints how fast each watched value changes per
VBlank in each mode, measured only between its first and last change (so hitting a wall or
stopping does not dilute it), and the ratio (2.00 = runs at double speed under 60 Hz).

    .venv/bin/python games3ds/oras/notes/ab_60hz.py [state] [frames] [keys]
"""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
sys.path.insert(0, os.path.join(ROOT, "games3ds", "tools"))
from emu3ds import Emu3DS  # noqa: E402

FLAG = 0x08C650C1
WATCH = {  # name: (address, type)
    "update counter": (0x082B6CBC, "u32"),
    "vblank counter": (0x08C3BEB4, "u32"),
    "player X": (0x0824A864, "f32"),
    "player tile X": (0x082C8734, "f32"),
}

state = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, "games3ds/oras/states/field.st")
frames = int(sys.argv[2]) if len(sys.argv) > 2 else 60
keys = sys.argv[3] if len(sys.argv) > 3 else "RIGHT"

emu = Emu3DS(os.path.join(ROOT, "roms", "Pokemon Omega Ruby.3ds"))
extra = {}
if len(sys.argv) > 4:  # extra watches "name=0xADDR:type,..."
    for w in sys.argv[4].split(","):
        n, rest = w.split("=")
        a, t = rest.split(":")
        WATCH[n] = (int(a, 16), t)

res = {}


def _rate(v):
    ch = [i for i in range(1, len(v)) if v[i] != v[i - 1]]
    if not ch:
        return 0.0
    first, last = ch[0] - 1, ch[-1]
    return (v[last] - v[first]) / (last - first)


for mode in ("30 Hz (orig)", "60 Hz forced"):
    emu.load_state(state)
    emu.run(2)  # settle
    tr = {n: [emu.read(a, t)] for n, (a, t) in WATCH.items()}
    for _ in range(frames):
        if mode.startswith("60"):
            emu.write(FLAG, 0, 1)
        emu.step(keys)
        for n, (a, t) in WATCH.items():
            tr[n].append(emu.read(a, t))
    res[mode] = {n: _rate(v) for n, v in tr.items()}
    emu.screenshot(os.path.join(ROOT, "out", "oras", f"ab_{mode[:2]}.png"))

print(f"{frames} VBlanks, keys {keys!r}: change per VBlank")
print(f"{'value':16} {'30 Hz':>9} {'60 Hz':>9} {'ratio':>6}")
a, b = res.values()
for n in WATCH:
    r = b[n] / a[n] if a[n] else float("nan")
    print(f"{n:16} {a[n]:9.4f} {b[n]:9.4f} {r:6.2f}")
