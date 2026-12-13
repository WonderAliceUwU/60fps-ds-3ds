"""IE1 match: mean duration (VBlanks) of each player state (player+0xFC), original vs LIVE60.

    .venv/bin/python games3ds/ie123/notes/statedur.py <state> <frames> [--off 0xFC]

States whose episodes are much shorter (or more frequent) in the patched build still count per update.
"""
import json, os, subprocess, sys
from collections import defaultdict
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
a = sys.argv[1:]
off = int(a[a.index("--off") + 1], 0) if "--off" in a else 0xFC
if a[0] == "--child":
    from ie import make_emu
    e = make_emu(a[1])
    if a[3] == "1":
        from patch60 import apply; apply(e)
    MGR = 0x0862210C
    t = e.read(MGR + 0xB40)
    ps = [e.read(t + 8 + 4 * i) for i in range(22)]
    cur = [None] * 22; ln = [0] * 22; d = defaultdict(list)
    for f in range(1, int(a[2]) + 1):
        e.touch = (50, 220) if f % 90 < 6 else None
        e.step(None)
        for i, p in enumerate(ps):
            s = e.read(p + off) & 0xFFFF
            if s == cur[i]:
                ln[i] += 1
            else:
                if cur[i] is not None and f > 1:
                    d[cur[i]].append(ln[i])
                cur[i], ln[i] = s, 1
    print(json.dumps({k: v for k, v in d.items()}))
    sys.exit()
procs = [subprocess.Popen([sys.executable, __file__, "--child", a[0], a[1], str(p)] + a[2:], stdout=subprocess.PIPE,
                          stderr=subprocess.DEVNULL, text=True) for p in (0, 1)]
o, q = [json.loads(p.communicate()[0].strip().splitlines()[-1]) for p in procs]
print("state  n_orig  n_patch  mean_orig  mean_patch")
for k in sorted(set(o) | set(q), key=int):
    x, y = o.get(k, []), q.get(k, [])
    mx = sum(x) / len(x) if x else 0
    my = sum(y) / len(y) if y else 0
    flag = " <" if x and y and (my < 0.7 * mx or len(y) > 1.5 * len(x) + 3) else ""
    print(f"{int(k):#6x} {len(x):6d} {len(y):8d} {mx:10.1f} {my:11.1f}{flag}")
