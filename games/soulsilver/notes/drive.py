"""Drive the game with scripted inputs from a fresh boot or a state, save a scratch state and a screenshot.
    drive.py <in: boot|state.dst> <out.dst> [--fast] STEP...
STEP = KEY:hold:wait ("-" = no key) or KEY*N:hold:wait (repeat N times); T@x,y:hold:wait touches the
bottom screen at (x, y).
--fast runs the limiter-off travel mode (2x speed); the original word is written back before saving."""
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "../../../tools"))
from ds import Emu
SITE, ON, OFF = 0x02000DF8, 0xE006, 0xD106
a = sys.argv[1:]
fast = "--fast" in a; a = [x for x in a if x != "--fast"]
src, dst, steps = a[0], a[1], a[2:]
e = Emu("roms/Pokemon SoulSilver.nds")
if src != "boot":
    e.load_state(src)
for s in steps:
    k, d, w = s.split(":")
    n = 1
    if "*" in k:
        k, n = k.split("*"); n = int(n)
    for _ in range(n):
        if fast: e.write(SITE, ON, 2)
        if k.startswith("T@"):
            x, y = map(int, k[2:].split(","))
            e.e.input.touch_set_pos(x, y); e.run(int(d)); e.e.input.touch_release(); e.run(int(w))
            continue
        e.run(int(d) + int(w), inputs=[(0, int(d), k)] if k != "-" else [])
e.write(SITE, OFF, 2)
e.run(2)
e.save_state(dst)
e.screenshot(os.path.splitext(dst)[0] + ".png")
print("frame", e.frame, "->", dst)
