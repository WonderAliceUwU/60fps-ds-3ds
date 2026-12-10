"""Per-frame top-screen changes and player position. python smooth.py <state> <frames> <KEY|-> [--patch] [--shots dir]
Prints a string: '#' = top screen changed since the previous frame, '.' = identical; and z per frame."""
import os, sys, hashlib
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "../../../tools"))
from ds import Emu
from codes import read_codes
a = sys.argv[1:]
patch = "--patch" in a
shots = a[a.index("--shots") + 1] if "--shots" in a else None
emu = Emu("roms/Pokemon Black.nds"); emu.load_state(a[0])
if patch:
    emu.set_codes(read_codes(os.path.join(os.path.dirname(__file__), "../codes.txt")))
n = int(a[1]); key = a[2]
prev = None; s = ""
for f in range(n):
    emu.step([key] if key != "-" else [])
    img = emu.e.screenshot()
    top = img.crop((0, 0, 256, 192)).tobytes()
    h = hashlib.md5(top).hexdigest()
    s += "." if h == prev else "#"
    prev = h
    if shots:
        os.makedirs(shots, exist_ok=True); img.crop((0, 0, 256, 192)).save(f"{shots}/{f:03d}.png")
print(s)
