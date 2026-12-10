"""How often a step overruns one frame in the ORIGINAL game (frameCounter != 0 at the extra-wait check).
    overrun.py <state> <frames> [keys]"""
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "../../../tools"))
from ds import Emu
e = Emu("roms/Pokemon SoulSilver.nds"); e.load_state(f"games/soulsilver/states/{sys.argv[1]}.dst")
c = {"n": 0, "over": 0}
def hit(em):
    c["n"] += 1
    if em.read(0x021D110C + 0x30): c["over"] += 1
e.on_exec(0x02000DF6, hit)
k = sys.argv[3] if len(sys.argv) > 3 else ""
e.run(int(sys.argv[2]), inputs=[(0, int(sys.argv[2]), k)] if k else [])
print(f"state {sys.argv[1]}: {c['over']}/{c['n']} steps overran one frame")
