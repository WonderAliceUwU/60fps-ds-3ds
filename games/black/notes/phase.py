"""Per frame: which field phases ran (L logic, X extra draw, D normal draw) and a pixel metric.
python phase.py <state> <warm frames> <frames> [x0,y0,x1,y1 region to hash]"""
import os, sys, zlib
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "../../../tools"))
sys.path.insert(0, os.path.dirname(__file__))
from ds import Emu
from codes import read_codes
from cave import DRAW_BLX, LOGIC_BLX, EXTRA_BLX
emu = Emu("roms/Pokemon Black.nds"); emu.load_state(sys.argv[1])
emu.set_codes(read_codes(os.path.join(os.path.dirname(__file__), "../codes.txt")))
emu.run(int(sys.argv[2]))
reg = tuple(map(int, sys.argv[4].split(","))) if len(sys.argv) > 4 else (0, 0, 256, 192)
ph = []
emu.on_exec(LOGIC_BLX, lambda e: ph.append("L"))
emu.on_exec(EXTRA_BLX, lambda e: ph.append("X"))
emu.on_exec(DRAW_BLX, lambda e: ph.append("D"))
emu.on_exec(0x0218CC34, lambda e: ph.append("a"))
for i in range(int(sys.argv[3])):
    ph.clear(); emu.step()
    im = emu.e.screenshot().convert("RGB").crop(reg)
    sky = sum(1 for p in im.getdata() if p == (128, 192, 240))
    print(i, "".join(ph).ljust(6), f"{zlib.crc32(im.tobytes()):08X} clear-colour px {sky}")
