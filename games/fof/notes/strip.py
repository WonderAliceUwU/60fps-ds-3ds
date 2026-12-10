"""Filmstrip of the bottom screen around the player, original vs patch. strip.py state 'sched' start n every out.png"""
import sys
sys.path.insert(0, "tools")
from ds import Emu
from codes import read_codes
from PIL import Image
e = Emu("roms/Spider-Man Friend or Foe.nds")
st, sched, start, n, every, out = sys.argv[1], eval(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4]), int(sys.argv[5]), sys.argv[6]
rows = []
for label in ("orig", "patch"):
    e.load_state(st); e.set_codes(read_codes("games/fof/codes.txt") if label == "patch" else [])
    ims = []
    for f in range(start + n * every):
        e.step([k for s, d, k in sched if s <= f < s + d])
        if f >= start and (f - start) % every == 0:
            ims.append(e.e.screenshot().crop((40, 220, 216, 372)))
    rows.append(ims)
m = Image.new("RGB", (176 * n, 304))
for r, ims in enumerate(rows):
    for i, im in enumerate(ims): m.paste(im, (176 * i, 152 * r))
m.save(out)
