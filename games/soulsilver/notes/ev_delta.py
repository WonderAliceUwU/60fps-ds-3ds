"""Event start deltas (patch - original, 30 fps steps) from event_probe.py output (out/ss_ev_*.json),
sorted by original time: shows where the patch drifts.   ev_delta.py [--from T]"""
import json, sys
a = json.load(open("out/ss_ev_original.json"))["runs"]
b = json.load(open("out/ss_ev_patch.json"))["runs"]
t0 = float(sys.argv[sys.argv.index("--from") + 1]) if "--from" in sys.argv else 0
rows = []
for n in set(a) | set(b):
    if n in ("exec_screen_fade",):
        continue
    ra, rb = a.get(n, []), b.get(n, [])
    for i in range(max(len(ra), len(rb))):
        x = ra[i] if i < len(ra) else None
        y = rb[i] if i < len(rb) else None
        rows.append((x[0] if x else 1e9, n, x, y))
for t, n, x, y in sorted(rows):
    if t < t0: continue
    fx = f"{x[0]:g}-{x[1]:g}({x[2]})" if x else "-"
    fy = f"{y[0]:g}-{y[1]:g}({y[2]})" if y else "-"
    d = f"{y[0] - x[0]:+g}" if x and y else "?"
    print(f"{d:>6} {n:16s} {fx:22s} {fy}")
