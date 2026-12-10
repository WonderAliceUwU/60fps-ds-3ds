"""How often each rescale function runs (and with which delta r1) from a state, with the patch.
    hooks.py <state> <frames> [keys]"""
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "../../../tools"))
from ds import Emu
from codes import read_codes
H = {"sprite": 0x020249B0, "billboard": 0x020243A4, "e3dloop": 0x02018124, "e3d": 0x0201815C,
     "simple3d": 0x020698E8, "walk": 0x020624CC, "spot": 0x020627B0}
e = Emu("roms/Pokemon SoulSilver.nds")
e.load_state(f"games/soulsilver/states/{sys.argv[1]}.dst")
c = {k: {} for k in H}
for k, a in H.items():
    def f(em, k=k):
        r = em.regs()
        v = r.get("r1", r.get("R1", 0))
        c[k][v] = c[k].get(v, 0) + 1
    e.on_exec(a, f)
keys = sys.argv[3] if len(sys.argv) > 3 else ""
e.run(int(sys.argv[2]), inputs=[(0, int(sys.argv[2]), keys)] if keys else [])
for k in H: print(k, {hex(v): n for v, n in sorted(c[k].items(), key=lambda x: -x[1])[:5]})
