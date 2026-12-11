"""Share of battle time at 60 / 30 and why (delivered codes + "Battles at 60"), A every N steps.
    battle_share.py <state> <N> <frames>"""
import sys, os
sys.path.insert(0, os.path.dirname(__file__))
from battle_probe import codes_for, G
from ds import Emu
e = Emu("roms/Pokemon SoulSilver.nds"); e.load_state(f"{G}/states/{sys.argv[1]}.dst")
e.set_codes(codes_for(["Battles at 60"]))
OV = {0x29007809: "ov7 anim", 0x28057C68: "ov8 bag", 0x20D51C06: "ov10 menu"}
cnt = {}
def step(em):
    app = em.read(em.read(0x02111860 + 0xC) + 0x1C)
    pm = em.read(app) if app else 0
    child = em.read(pm + 4) if pm else 0
    if child and em.read(child + 4) == 0x0203E3AD:
        why = "60" if em.read(0x023DF0FA, "u8") else (
            "30 proc%d" % em.read(child + 0x14) if em.read(child + 0x14) != 9 else
            "30 " + OV.get(em.read(0x0221BE24), "other overlay"))
    else:
        why = "not battle"
    cnt[why] = cnt.get(why, 0) + (0.5 if em.read(0x023DF0F0, "u8") else 1)
e.on_exec(0x02000E28, step)
n = int(sys.argv[2]); fr = int(sys.argv[3])
e.run(fr, inputs=[(f, 6, "A") for f in range(0, fr, 2 * n)])
tot = sum(v for k, v in cnt.items() if k != "not battle")
for k, v in sorted(cnt.items(), key=lambda x: -x[1]): print(f"{k:22s} {v:7.1f} steps (30 fps time) {100 * v / tot if k != 'not battle' else 0:5.1f} %")
