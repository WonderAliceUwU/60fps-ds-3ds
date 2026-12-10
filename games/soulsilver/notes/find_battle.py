"""Walk back and forth in tall grass from a state until a wild battle starts (battle app = field child),
then run <wait> more frames and save the state (scratch or a new numbered state).
    find_battle.py <in.dst> <out.dst> <dir1> <dir2> [wait=400]"""
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "../../../tools"))
from ds import Emu
src, dst, d1, d2 = sys.argv[1:5]; wait = int(sys.argv[5]) if len(sys.argv) > 5 else 400
e = Emu("roms/Pokemon SoulSilver.nds"); e.load_state(src)
r = e.read
def battle():
    man = r(0x02111860 + 0xC)
    if not man or r(man + 4) != 0x0203DEBD: return False
    pm = r(r(man + 0x1C)); ch = r(pm + 4) if pm else 0
    return bool(ch) and r(ch + 4) == 0x0203E3AD
for i in range(400):
    e.run(16, inputs=[(0, 16, d1 if i % 2 else d2)])
    if battle():
        break
else:
    sys.exit("no battle")
e.run(wait)
assert not os.path.exists(dst + ".xz") and not os.path.exists(dst), "exists"
e.save_state(dst); e.screenshot("out/ss_found_battle.png"); print("battle after", i, "moves ->", dst)
