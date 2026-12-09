"""Same-time screen compare: runs original and the delivered codes (+ "Battles at 60") from a state with the
same keys in 30 fps time, and reports at each whole step t where the top screen differs (bbox, pixels).
    screen_diff.py <state> <t_end> "<t>:<KEYS>:<dur>,..."
Each mode runs in its own process (two Emu in one process crash); shots go to out/sd/<mode>/."""
import sys, os, subprocess
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "../../../tools"))
from ds import Emu
from codes import read_groups, split_groups, chunked, load_game
from PIL import ImageChops
def run(mode):
    e = Emu("roms/Pokemon Platinum.nds"); e.load_state(f"games/plat/states/{sys.argv[1]}.dst")
    if mode == "patch":
        m, x = split_groups(read_groups("games/plat/codes.txt")); g = load_game("games/plat")["guard"]
        e.set_codes([c for p in chunked([c for _, cs in m for c in cs], g, True) + [p for n, cs in x
                     if n == "Battles at 60" for p in chunked(cs, g, True)] for c in p])
    inputs = [(float(t), k, float(d)) for t, k, d in (i.split(":") for i in sys.argv[3].split(","))]
    clock = {"t": 0.0}
    e.on_exec(0x02000DF8, lambda em: clock.__setitem__("t", clock["t"] + (0.5 if em.read(0x023DF0F0, "u8") else 1.0)))
    D = f"out/sd/{mode}"; os.makedirs(D, exist_ok=True)
    for f in os.listdir(D): os.remove(f"{D}/{f}")
    while clock["t"] < float(sys.argv[2]):
        keys = [k for t, ks, d in inputs if t <= clock["t"] < t + d for k in ks.split("+")]
        e.step(keys)
        if clock["t"] == int(clock["t"]):
            e.e.screenshot().crop((0, 0, 256, 192)).convert("RGB").save(f"{D}/{int(clock['t']):05d}.png")
if len(sys.argv) > 4 and sys.argv[4] in ("original", "patch"):
    run(sys.argv[4]); sys.exit()
for m in ("original", "patch"):
    subprocess.run([sys.executable, __file__] + sys.argv[1:4] + [m], check=True)
from PIL import Image
load = lambda m: {int(f[:5]): Image.open(f"out/sd/{m}/{f}") for f in os.listdir(f"out/sd/{m}")}
a, b = load("original"), load("patch")
diff = []
for t in sorted(set(a) & set(b)):
    d = ImageChops.difference(a[t], b[t])
    if (bb := d.getbbox()):
        diff.append((t, bb, sum(1 for p in d.convert("L").getdata() if p > 8)))
print(f"{len(diff)}/{len(set(a) & set(b))} steps differ")
for r in diff[:40]: print(r)
