"""Flicker finder (port of games/plat/notes/flicker.py): runs the delivered codes + "Battles at 60" from a
state and reports A-B-A frame patterns on the top screen (a frame different from two equal neighbours).
    flicker.py <state> <t0> <t1> [script] [--bottom]   (t in 30 fps steps, script as in battle_probe.py;
    --bottom checks the bottom screen: battle command/move menus)"""
import sys, os
sys.path.insert(0, os.path.dirname(__file__))
from battle_probe import codes_for, parse_script, G
from ds import Emu
from PIL import ImageChops
e = Emu("roms/Pokemon SoulSilver.nds"); e.load_state(f"{G}/states/{sys.argv[1]}.dst")
e.set_codes(codes_for(["Battles at 60"]))
BOX = (0, 192, 256, 384) if "--bottom" in sys.argv else (0, 0, 256, 192)
sys.argv = [a for a in sys.argv if a != "--bottom"]
t0, t1 = float(sys.argv[2]), float(sys.argv[3])
inputs = parse_script(sys.argv[4], t1) if len(sys.argv) > 4 else []
clock = {"t": 0.0}
e.on_exec(0x02000DF8, lambda em: clock.__setitem__("t", clock["t"] + (0.5 if em.read(0x023DF0F0, "u8") else 1.0)))
hist, hits = [], []
while clock["t"] < t1:
    keys = [k for t, ks, d in inputs if t <= clock["t"] < t + d for k in ks.split("+")]
    touch = [k for k in keys if k.startswith("T@")]
    if touch:
        e.e.input.touch_set_pos(*map(int, touch[0][2:].replace("/", ",").split(",")))
    else:
        e.e.input.touch_release()
    e.step([k for k in keys if not k.startswith("T@")])
    if clock["t"] < t0:
        continue
    hist = (hist + [(clock["t"], e.e.screenshot().crop(BOX).convert("RGB"))])[-3:]
    if len(hist) == 3:
        a, b, c = (h[1] for h in hist)
        if ImageChops.difference(a, c).getbbox() is None and (bb := ImageChops.difference(a, b).getbbox()):
            hits.append((hist[1][0], bb))
print(f"{len(hits)} A-B-A frames", hits[:15])
