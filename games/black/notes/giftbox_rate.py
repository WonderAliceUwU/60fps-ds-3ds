"""Gift-box cutscene smoothness: from state 18 (facing the box), A taps every 30 frames until f400, then
print one char per frame: * = top+bottom screen picture changed, . = same as the previous frame.
python giftbox_rate.py [orig|patch] [frames=720]
Original: the box, ribbon and camera change every other frame (.*.*). Patch: every frame, except the
card fading in (~f270-315, 3D alpha at 30) and the white fade (~f420-470, brightness every 3 frames)."""
import os, sys, zlib
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "../../../tools"))
from ds import Emu
from codes import read_codes
g = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
mode = sys.argv[1] if len(sys.argv) > 1 else "patch"
n = int(sys.argv[2]) if len(sys.argv) > 2 else 720
emu = Emu("roms/Pokemon Black.nds"); emu.load_state(os.path.join(g, "states/18.dst"))
if mode == "patch":
    emu.set_codes(read_codes(os.path.join(g, "codes.txt")))
prev, s = None, ""
for i in range(n):
    emu.step(["A"] if (i % 30) < 4 and i < 400 else [])
    c = zlib.crc32(emu.e.screenshot().tobytes())
    s += "*" if c != prev else "."
    prev = c
for j in range(0, n, 60):
    print(f"{j:4d} {s[j:j + 60]}")
