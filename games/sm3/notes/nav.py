"""Drive the game from a state and save a screenshot (both screens) and optionally a state.
Usage: .venv/bin/python games/sm3/notes/nav.py <in.dst> "<script>" <out.png> [out.dst]
Script tokens (frames): K:KEYS:n hold keys n frames (KEYS joined with +, '-' = none),
S:x0:y0:x1:y1:n swipe over n frames, T:x:y:n tap. Prints player X/Y at the end."""
import sys
sys.path.insert(0, __import__("os").path.abspath(__file__ + "/../../../../tools"))
from ds import Emu
src, script, out = sys.argv[1], sys.argv[2], sys.argv[3]
e = Emu(__import__("os").path.abspath(__file__ + "/../../../../roms/Spider-Man 3.nds")); e.load_state(src)
for tok in script.split():
    p = tok.split(':')
    if p[0] == 'K':
        keys = [] if p[1] == '-' else p[1].split('+')
        for _ in range(int(p[2])): e.e.input.touch_release(); e.step(keys)
    elif p[0] == 'S':
        x0, y0, x1, y1, n = map(int, p[1:])
        for i in range(n):
            t = i / max(n - 1, 1); e.e.input.touch_set_pos(round(x0 + (x1 - x0) * t), round(y0 + (y1 - y0) * t)); e.step([])
        e.e.input.touch_release(); e.step([])
    elif p[0] == 'T':
        x, y, n = map(int, p[1:])
        for _ in range(n): e.e.input.touch_set_pos(x, y); e.step([])
        e.e.input.touch_release(); e.step([])
e.e.screenshot().save(out)
if len(sys.argv) > 4: e.save_state(sys.argv[4])
print('X', e.read(0x0225B570, 's32'), 'Y', e.read(0x0225B574, 's32'), 'G', e.read(0x02133CB8))
