"""Screens of original (top row) and patch (bottom row) at the same frames. compare.py state 'sched' frames every out.png"""
import sys
sys.path.insert(0, "tools")
from ds import Emu
from codes import read_codes
from PIL import Image
e = Emu("roms/Spider-Man Friend or Foe.nds")
st, sched, n, every, out = sys.argv[1], eval(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4]), sys.argv[5]
rows = []
for lab in ("orig", "patch"):
    e.load_state(st); e.set_codes(read_codes("games/fof/codes.txt") if lab == "patch" else [])
    ims = []
    for f in range(n):
        e.step([k for s, d, k in sched if s <= f < s + d])
        if f % every == every - 1: ims.append(e.e.screenshot().resize((128, 192)))
    rows.append(ims)
m = Image.new("RGB", (128 * len(rows[0]), 384))
for r, ims in enumerate(rows):
    for i, im in enumerate(ims): m.paste(im, (128 * i, 192 * r))
m.save(out)
