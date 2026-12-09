"""Usage: .venv/bin/python games/sm3/notes/strip.py <in.dst> <frames> "<inputs>" <every> <out.png> [save.dst]: screenshots (top screen) every N frames in a grid."""
import sys
sys.path.insert(0, __import__("os").path.abspath(__file__ + "/../../../../tools"))
from ds import Emu, parse_keys
from PIL import Image
import os; FULL=int(os.environ.get("FULL","0"))
src, frames, spec, every, out = sys.argv[1], int(sys.argv[2]), sys.argv[3], int(sys.argv[4]), sys.argv[5]
e = Emu(__import__("os").path.abspath(__file__ + "/../../../../roms/Spider-Man 3.nds")); e.load_state(src)
inp = []; taps = []
for t in spec.split():
    if t.startswith('T'):
        _, a, d, x, y = t.split(':'); taps.append((int(a), int(d), int(x), int(y)))
    else:
        a, d, k = t.split(':'); inp.append((int(a), int(d), k))
shots = []
for f in range(frames):
    held = [k for s, d, ks in inp if s <= f < s + d for k in parse_keys(ks)]
    tp = [(x, y) for a, d, x, y in taps if a <= f < a + d]
    if tp: e.e.input.touch_set_pos(*tp[0])
    else: e.e.input.touch_release()
    e.step(held)
    if (f + 1) % every == 0:
        shots.append(e.e.screenshot().crop((0, 192 if FULL==2 else 0, 256, 384 if FULL else 192)))
cols = 4; rows = (len(shots) + cols - 1) // cols
g = Image.new('RGB', (256 * cols, (384 if FULL==1 else 192) * rows))
for i, s in enumerate(shots): g.paste(s, ((i % cols) * 256, (i // cols) * (384 if FULL==1 else 192)))
g = g.resize((g.width // 2, g.height // 2)); g.save(out)
if len(sys.argv) > 6: e.save_state(sys.argv[6])
