"""Find RAM words whose per-real-time rate is ~3x with the patch. fastscan.py state frames [keys]"""
import sys, array
sys.path.insert(0, "tools")
from ds import Emu
from codes import read_codes
e = Emu("roms/Spider-Man Friend or Foe.nds")
st, n = sys.argv[1], int(sys.argv[2]); keys = sys.argv[3].split("+") if len(sys.argv) > 3 else []
def snap(): return array.array("i", bytes(e.mem.unsigned[0x02100000:0x023E0000]))
res = {}
for lab in ("orig", "patch"):
    e.load_state(st); e.set_codes(read_codes("games/fof/codes.txt") if lab == "patch" else [])
    e.run(6); a = snap(); e.run(n, [(0, n, "+".join(keys))] if keys else []); b = snap()
    res[lab] = (a, b)
(oa, ob), (pa, pb) = res["orig"], res["patch"]
for i in range(len(oa)):
    do = ob[i] - oa[i]; dp = pb[i] - pa[i]
    if do and 2.4 <= dp / do <= 3.6 and abs(do) >= 4 and oa[i] == pa[i] or (do and 2.4 <= dp / do <= 3.6 and abs(do) >= 4 and abs(oa[i]-pa[i]) < abs(do)):
        print(hex(0x02100000 + 4 * i), oa[i], do, dp)
