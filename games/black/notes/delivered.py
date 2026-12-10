"""Run the delivered form of codes.txt (guarded parts, block writes) from boot or a state.
python delivered.py boot   -> boots 900 frames with the codes on (firmware-free boot in DeSmuME), screenshot
python delivered.py walk   -> state 2, walk down 40 frames: top-screen change string + scroll per frame"""
import os, sys, hashlib
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "../../../tools"))
from ds import Emu
from codes import read_codes, chunked, load_game
g = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
gm = load_game(g)
parts = chunked(read_codes(os.path.join(g, "codes.txt")), gm.get("guard"), gm.get("blocks", False))
codes = [c for p in parts for c in p]
emu = Emu("roms/Pokemon Black.nds")
if sys.argv[1] == "boot":
    emu.set_codes(codes); emu.run(900)
    emu.screenshot("/tmp/black_boot.png" if len(sys.argv) < 3 else sys.argv[2]); print("booted")
else:
    emu.load_state(os.path.join(g, "states/2.dst")); emu.set_codes(codes)
    s, last = "", None
    for f in range(40):
        emu.step(["DOWN"])
        h = hashlib.md5(emu.e.screenshot().crop((0, 0, 256, 192)).tobytes()).hexdigest()
        s += "." if h == last else "#"; last = h
    print(s)
