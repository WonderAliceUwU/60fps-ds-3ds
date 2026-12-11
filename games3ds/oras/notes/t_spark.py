"""Sparkle bench: t_spark.py <orig|patch> <frames> [names] -> per-VBlank crops of the sparkle box
(spark.st, top screen around (100..170, 100..160)) as a montage out/oras/spark/<mode>.png and a
per-VBlank signature (bright pixel count, hash) on stdout."""
import sys, os, hashlib
ROOT = __import__("os").path.abspath(__file__ + "/../../../..")
sys.path[:0] = [ROOT + "/games3ds/tools", ROOT + "/games3ds/oras/notes"]
from emu3ds import Emu3DS
from PIL import Image
mode, n = sys.argv[1], int(sys.argv[2])
emu = Emu3DS(ROOT + "/roms/Pokemon Omega Ruby.3ds"); emu.run(1)
emu.load_state(ROOT + "/games3ds/oras/states/spark.st")
if mode == "patch":
    from patch60 import apply
    apply(emu, sys.argv[3].split(",") if len(sys.argv) > 3 else None)
BOX = (80, 80, 190, 170)
crops, sig = [], []
p = ROOT + f"/out/oras/spark/_t{os.getpid()}.png"
for f in range(n):
    if mode != "orig":
        emu.write(0x08C650C1, 0, 1)
    emu.step(None)
    emu.screenshot(p)
    im = Image.open(p).convert("RGB").crop(BOX)
    crops.append(im)
    px = im.load()
    br = sum(1 for x in range(im.width) for y in range(im.height) if sum(px[x, y]) > 600)
    sig.append((br, hashlib.md5(im.tobytes()).hexdigest()[:6]))
cols = 12
W, H = BOX[2] - BOX[0], BOX[3] - BOX[1]
m = Image.new("RGB", (cols * W, ((n + cols - 1) // cols) * H))
for i, c in enumerate(crops):
    m.paste(c, ((i % cols) * W, (i // cols) * H))
m.save(f"{ROOT}/out/oras/spark/{mode}.png")
print(" ".join(f"{b}:{h}" for b, h in sig))
