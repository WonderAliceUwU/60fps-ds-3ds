"""Side-by-side montage of screenshots: mont.py <out.png> <img>..."""
import sys
from PIL import Image
ims = [Image.open(f) for f in sys.argv[2:]]
w = Image.new("RGB", (sum(i.width for i in ims), max(i.height for i in ims)))
x = 0
for im in ims:
    w.paste(im, (x, 0)); x += im.width
w.save(sys.argv[1])
