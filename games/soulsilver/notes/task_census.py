"""SysTask callbacks per step from a state (original): callback -> (manager slot, steps it ran in).
Also prints FieldSystem +0x10 task words.   task_census.py <state> <frames> ["f:KEYS:dur,..." (frames)]"""
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "../../../tools"))
from ds import Emu
e = Emu("roms/Pokemon SoulSilver.nds")
e.load_state(f"games/soulsilver/states/{sys.argv[1]}.dst")
SYS = 0x021D110C
mgr = {e.read(SYS + o): n for o, n in ((0x18, "main"), (0x1C, "vblank"), (0x20, "x20"), (0x24, "print"))}
seen = {}; step = [0]
def cb(em):
    r = em.regs(); k = (r["r2"], mgr.get(r["r5"], hex(r["r5"])))
    s = seen.setdefault(k, set()); s.add(step[0])
e.on_exec(0x0201F8A8, cb)
e.on_exec(0x02000E28, lambda em: step.__setitem__(0, step[0] + 1))
k = sys.argv[3] if len(sys.argv) > 3 else ""
n = int(sys.argv[2])
e.run(n, inputs=[(int(f), int(d), ks) for f, ks, d in (i.split(":") for i in k.split(","))] if k else [])
fs = e.read(e.read(0x02111860 + 0xC) + 0x1C)
t = e.read(fs + 0x10)
print("steps", step[0], "FieldSystem", hex(fs), "task", hex(t), [hex(e.read(t + i)) for i in range(0, 0x20, 4)] if t else "")
for (c, m), s in sorted(seen.items(), key=lambda x: (x[0][1], x[0][0])):
    print(f"{c:08X} {m:7s} {len(s)}")
