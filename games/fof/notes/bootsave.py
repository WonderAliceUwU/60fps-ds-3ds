"""Boot with an imported battery save (out/fof/full.dsv): bootsave.py 'sched' total shotevery [save_state].
Same schedule format as boot.py; screens to out/fof/boot/m.png."""
import sys, os, glob
sys.path.insert(0, "tools")
from ds import Emu
from PIL import Image
e = Emu("roms/Spider-Man Friend or Foe.nds")
assert e.e.backup.import_file(os.path.abspath("out/fof/full.dsv")); e.e.reset()
sched = eval(sys.argv[1]); total = int(sys.argv[2]); shot = int(sys.argv[3])
for f in glob.glob("out/fof/boot/*.png"): os.remove(f)
ims = []
for f in range(total):
    held = []
    for s in sched:
        if s[0] <= f < s[0] + s[1]:
            if s[2] == "T": e.e.input.touch_set_pos(s[3], s[4])
            else: held.append(s[2])
    if not any(s[2] == "T" and s[0] <= f < s[0] + s[1] for s in sched): e.e.input.touch_release()
    e.step(held)
    if f % shot == shot - 1: ims.append(e.e.screenshot().resize((128, 192)))
m = Image.new("RGB", (128 * 8, 192 * ((len(ims) + 7) // 8)))
for i, im in enumerate(ims): m.paste(im, ((i % 8) * 128, (i // 8) * 192))
m.save("out/fof/boot/m.png")
if len(sys.argv) > 4: e.save_state(sys.argv[4])
