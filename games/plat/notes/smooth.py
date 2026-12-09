"""How much of the battle picture really moves at 60: with the patch, for each step pair, does the
screen change on the odd (in-between) step? Prints per t-window: steps, % of in-between steps whose top
screen differs from the previous step (100 % = everything moving is smooth at 60).
    smooth.py <state> <script> <t0-t1,...>"""
import sys, os, hashlib
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "../../../tools"))
from ds import Emu
from codes import read_groups, split_groups, chunked, load_game
e = Emu("roms/Pokemon Platinum.nds"); e.load_state(f"games/plat/states/{sys.argv[1]}.dst")
m, x = split_groups(read_groups("games/plat/codes.txt"))
g = load_game("games/plat")["guard"]  # delivered form: parts, block writes, guard
e.set_codes([c for p in chunked([c for _, cs in m for c in cs], g, True) + [p for n, cs in x if n == "Battles at 60"
             for p in chunked(cs, g, True)] for c in p])
inputs = [(float(t), k, float(d)) for t, k, d in (i.split(":") for i in sys.argv[2].split(","))]
wins = [tuple(map(float, w.split("-"))) for w in sys.argv[3].split(",")]
clock = {"t": 0.0, "n": 0}
def st(em):
    clock["t"] += 0.5 if em.read(0x023DF0F0, "u8") else 1.0; clock["n"] += 1
e.on_exec(0x02000DF8, st)
prev = None; stats = {w: [0, 0, 0] for w in wins}
while clock["t"] < max(b for a, b in wins):
    keys = [k for t, ks, d in inputs if t <= clock["t"] < t + d for k in ks.split("+")]
    n0 = clock["n"]; e.step(keys)
    if clock["n"] == n0: continue
    img = e.e.screenshot(); top = img.crop((0, 0, 256, 192)).tobytes()
    h = hashlib.md5(top).digest()
    odd = e.read(0x023DF415, "u8") & 1
    for w in wins:
        if w[0] <= clock["t"] < w[1]:
            s = stats[w]; s[0] += 1
            if prev is not None and h != prev:
                s[1 + (0 if odd else 1)] += 1
    prev = h
for w, (n, codd, ceven) in stats.items():
    print(f"t {w[0]:g}-{w[1]:g}: {n} steps, changed on odd steps {codd}, on even steps {ceven}")
