"""IE1 live match play at real 60 Hz (patch60 LIVE60): original vs patched at the same VBlank (same real time).

    [EXTRA=addr[:type],...] .venv/bin/python games3ds/ie123/notes/live.py <state> <frames> ["<matchab script>"] [--every N] [--cols c,c]

Runs matchab.py's children (original, patched) and prints every N frames the original/patched values of the
match counters, clock, camera and ball, plus the mean distance walked by the 22 players since frame 1 and
the mean player-position gap between the builds (px). Columns as in matchab (clk d28 9ee0 camx camy bx by bh
pN.x ...). Same behaviour per real second = the columns track each other.
"""
import json, os, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__))
a = [x for x in sys.argv[1:]]
every = int(a[a.index("--every") + 1]) if "--every" in a else 10
cols = a[a.index("--cols") + 1].split(",") if "--cols" in a else ["clk", "d28", "9ee0", "camx", "bx", "by", "bh"]
pos = [x for i, x in enumerate(a) if not x.startswith("--") and (i == 0 or a[i - 1] not in ("--every", "--cols"))]
st, n, script = pos[0], int(pos[1]), (pos[2] if len(pos) > 2 else "")
res = []
for p in (0, 1):
    r = subprocess.run([sys.executable, os.path.join(HERE, "matchab.py"), "--child", st, str(n), script, str(p)],
                       capture_output=True, text=True)
    res.append(json.loads(r.stdout.strip().splitlines()[-1]))
o, q = res
names = ["clk", "d28", "9ee0", "camx", "camy", "bx", "by", "bh"] + [f"p{i}.{k}" for i in range(22) for k in ("x", "y", "v", "st")]
names += [x.partition(":")[0] for x in filter(None, os.environ.get("EXTRA", "").split(","))]   # EXTRA=addr[:type],... (matchab)
ix = [names.index(c) for c in cols]


def walked(rows, f):
    d = 0
    for i in range(22):
        b = 8 + 4 * i
        d += sum(((rows[g][b] - rows[g - 1][b]) ** 2 + (rows[g][b + 1] - rows[g - 1][b + 1]) ** 2) ** .5 for g in range(1, f + 1))
    return d / 22 / 4096


def ball(rows, f):
    return sum(((rows[g][5] - rows[g - 1][5]) ** 2 + (rows[g][6] - rows[g - 1][6]) ** 2) ** .5 for g in range(1, f + 1)) / 4096


def gap(f):
    return sum(((o[f][8 + 4 * i] - q[f][8 + 4 * i]) ** 2 + (o[f][9 + 4 * i] - q[f][9 + 4 * i]) ** 2) ** .5 for i in range(22)) / 22 / 4096


print("frame " + " ".join(f"{c:>21}" for c in cols) + "   walked o/p    ball o/p    gap")
for f in range(every - 1, n, every):
    v = " ".join(f"{o[f][i]:>10}/{q[f][i]:<10}" for i in ix)
    print(f"{f + 1:5d} {v}  {walked(o, f):6.1f}/{walked(q, f):<6.1f} {ball(o, f):6.0f}/{ball(q, f):<6.0f} {gap(f):5.1f}")
