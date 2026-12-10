"""Which overlays are loaded in a state (compare RAM to out/black/ovNNN.bin). python loaded.py <state>"""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "../../../tools"))
from ds import Emu
root = os.path.join(os.path.dirname(__file__), "../../../out/black")
emu = Emu("roms/Pokemon Black.nds"); emu.load_state(sys.argv[1]); emu.run(1)
for l in open(os.path.join(root, "map.txt")):
    n, a, s = l.split(); a = int(a, 16); s = int(s)
    if not n.startswith("ov"): continue
    d = open(os.path.join(root, n), "rb").read()
    k = min(len(d), 0x400)
    ok = sum(emu.read(a + i, "u8") == d[i] for i in range(0, k, 4))
    if ok >= k // 4 * 0.97 and k >= 64:
        print(n[:-4], hex(a), len(d))
