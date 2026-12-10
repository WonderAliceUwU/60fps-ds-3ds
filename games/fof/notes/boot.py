"""Boot exploration: [--from state] schedule total shotevery [save]. Screens to out/fof/boot/m.png."""
import sys, os, glob
sys.path.insert(0, "tools")
from ds import Emu
from PIL import Image
a = sys.argv[1:]
e = Emu("roms/Spider-Man Friend or Foe.nds")
if a[0] == "--from":
    e.load_state(a[1]); a = a[2:]
sched = eval(a[0]); total = int(a[1]); shot = int(a[2])
os.makedirs("out/fof/boot", exist_ok=True)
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
    if f % shot == shot - 1:
        ims.append(e.e.screenshot().resize((128, 192)))
cols = 8
m = Image.new("RGB", (128 * cols, 192 * ((len(ims) + cols - 1) // cols)))
for i, im in enumerate(ims): m.paste(im, ((i % cols) * 128, (i // cols) * 192))
m.save("out/fof/boot/m.png")
if len(a) > 3: e.save_state(a[3])
