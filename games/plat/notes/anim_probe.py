"""Billboard animation clock while walking: hook GetAndAdvanceAnim (0x02021804), track the
billboards' fx32 fields that move by the delta. Run: anim_probe.py original|patch"""
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "../../../tools"))
from ds import Emu
from codes import read_codes
e = Emu("roms/Pokemon Platinum.nds")
e.load_state("games/plat/states/4.dst")
if sys.argv[1] == "patch": e.set_codes(read_codes("games/plat/codes.txt"))
calls = {}
def hit(em):
    r = em.regs(); calls.setdefault(r["r0"], set()).add(r["r1"])
e.on_exec(0x02021804, hit)
e.run(30, inputs=[(0, 30, "UP")])
bbs = sorted(calls); print("deltas while walking", {hex(k): sorted(hex(x) for x in v) for k, v in calls.items()})
calls.clear()
def dump(b): return [e.read(b + o, "s32") for o in range(0, 0xC0, 4)]
b = 0x0234AFF8  # player billboard in state 4 (deltas 0x1000/0x4000 while walking)
calls.clear()
rows = []
for f in range(0, 64, 4):
    rows.append(dump(b)); e.run(4, inputs=[(0, 4, "UP")])
ch = [i for i in range(len(rows[0])) if len({r[i] for r in rows}) > 1]
print("billboard", hex(b))
for i in ch: print(f"+{i*4:02X}:", " ".join(str(r[i] >> 12 if abs(r[i]) > 0x1000 else r[i]) for r in rows))
