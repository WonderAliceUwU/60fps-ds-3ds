"""Flicker finder: runs the delivered codes (+ "Battles at 60") from a state and reports A-B-A frame
patterns on the top screen (a frame different from two equal neighbours), with where they are.
    flicker.py <state> <t0> <t1> [script]"""
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "../../../tools"))
from ds import Emu
from codes import read_groups, split_groups, chunked, load_game
from PIL import ImageChops
e = Emu("roms/Pokemon Platinum.nds"); e.load_state(f"games/plat/states/{sys.argv[1]}.dst")
m, x = split_groups(read_groups("games/plat/codes.txt")); g = load_game("games/plat")["guard"]
e.set_codes([c for p in chunked([c for _, cs in m for c in cs], g, True) + [p for n, cs in x if n == "Battles at 60"
             for p in chunked(cs, g, True)] for c in p])
t0, t1 = float(sys.argv[2]), float(sys.argv[3])
inputs = [(float(t), k, float(d)) for t, k, d in (i.split(":") for i in sys.argv[4].split(","))] if len(sys.argv) > 4 else []
clock = {"t": 0.0}
e.on_exec(0x02000DF8, lambda em: clock.__setitem__("t", clock["t"] + (0.5 if em.read(0x023DF0F0, "u8") else 1.0)))
hist, hits = [], []
while clock["t"] < t1:
    keys = [k for t, ks, d in inputs if t <= clock["t"] < t + d for k in ks.split("+")]
    e.step(keys)
    if clock["t"] < t0:
        continue
    hist = (hist + [(clock["t"], e.e.screenshot().crop((0, 0, 256, 192)).convert("RGB"))])[-3:]
    if len(hist) == 3:
        a, b, c = (h[1] for h in hist)
        if ImageChops.difference(a, c).getbbox() is None and (bb := ImageChops.difference(a, b).getbbox()):
            hits.append((hist[1][0], bb))
print(f"{len(hits)} A-B-A frames", hits[:15])
