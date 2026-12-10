"""Where a step spends its time: scanline (VCOUNT) + frame at checkpoints of the main loop, ORIGINAL game.
    profile.py <state> <frames> [keys] [extra hex addrs...]"""
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "../../../tools"))
from ds import Emu
e = Emu("roms/Pokemon SoulSilver.nds"); e.load_state(f"games/soulsilver/states/{sys.argv[1]}.dst")
P = {"start": 0x02000DAC, "commsys": 0x02000DD0, "runapp": 0x02000DE0, "tasks": 0x02000DE8,
     "tasks2": 0x02000DEE, "check": 0x02000DF4}
for a in sys.argv[4:]: P[a] = int(a, 16)
rows = []; cur = {}
def mk(name):
    def f(em):
        t = em.frame * 263 + em.read(0x04000006, "u16")
        if name == "start":
            if cur: rows.append(dict(cur))
            cur.clear()
        cur.setdefault(name, t)
    return f
for n, a in P.items(): e.on_exec(a, mk(n))
k = sys.argv[3] if len(sys.argv) > 3 and sys.argv[3] != "-" else ""
e.run(int(sys.argv[2]), inputs=[(0, int(sys.argv[2]), k)] if k else [])
names = list(P)
avg = {}
for r in rows:
    if all(n in r for n in names):
        for a, b in zip(names, names[1:]): avg.setdefault(a + "->" + b, []).append(r[b] - r[a])
for k2, v in avg.items(): print(f"{k2:20s} {sum(v)/len(v):7.1f} lines (max {max(v)})")
