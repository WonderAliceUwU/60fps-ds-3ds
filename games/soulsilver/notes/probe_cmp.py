"""Compare two battle_probe.py outputs (original, patch): same events, same runs; a run matches when its
start and end differ by <= 1 step (30 fps time) and its call count by <= 2 (particles_update is skipped:
the patch calls it every step). Prints mismatched runs, or OK.   probe_cmp.py <original.txt> <patch.txt>"""
import sys, re
def parse(p):
    out = {}
    for l in open(p):
        if l.startswith(("end", "Traceback")) or not l.strip():
            continue
        name, *runs = l.split()
        out[name] = [tuple(map(float, re.match(r"([\d.]+)-([\d.]+)\((\d+)\)", r).groups())) for r in runs]
    return out
a, b = parse(sys.argv[1]), parse(sys.argv[2])
bad = []
for n in sorted(set(a) | set(b)):
    if n == "particles_update":
        continue
    ra, rb = a.get(n, []), b.get(n, [])
    if len(ra) != len(rb):
        bad.append(f"{n}: {len(ra)} runs vs {len(rb)}")
    for x, y in zip(ra, rb):
        if abs(x[0] - y[0]) > 1 or abs(x[1] - y[1]) > 1 or abs(x[2] - y[2]) > 2:
            bad.append(f"{n}: {x[0]:g}-{x[1]:g}({x[2]:g}) vs {y[0]:g}-{y[1]:g}({y[2]:g})"); break
print("OK" if not bad else "\n".join(bad))
