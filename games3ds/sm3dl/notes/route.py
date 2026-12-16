"""Cold boot -> title -> new file (A) -> intro -> World 1 map -> 1-1, with a given save dir (mods).
Saves a state at each checkpoint as <name><suffix>.st and a screenshot.
Usage: route.py <save> <suffix> [last-checkpoint] [resume-from-checkpoint]
States made with a mod that enlarges bss (exheader) only load with that mod."""
import os, sys, time
sys.path.insert(0, os.path.dirname(__file__))
import sm
ROUTE = [
    ("welcome", "w:1800"),
    ("title", "A:4 w:120 A:4 w:120 B:4 w:200 A:4 w:200 A:6 w:200 A:6 w:300 A:6 w:300"),
    ("intro", "A:6 w:300 A:6 w:300 A:6 w:300 A:6 w:300 A:6 w:300"),
    ("w1map", "START:6 w:200 A:6 w:200 A:6 w:300 A:6 w:300" + " A:6 w:200" * 8),
    ("w11", "w:200 RIGHT:40 w:60 A:10 w:200 w:200 w:300"),
]
save, suffix = sys.argv[1], sys.argv[2]
last = sys.argv[3] if len(sys.argv) > 3 else ROUTE[-1][0]
start = sys.argv[4] if len(sys.argv) > 4 else None
emu = sm.make_emu(os.path.join(sm.STATES, start + suffix + ".st") if start else None, save=save)
names = [n for n, _ in ROUTE]
t = time.time()
for name, script in ROUTE[names.index(start) + 1 if start else 0:]:
    for step in script.split():
        k, f = step.rsplit(":", 1)
        emu.run(int(f), keys=None if k == "w" else k)
    emu.screenshot(f"{sm.OUT}/shots/route_{name}{suffix}.png")
    emu.save_state(os.path.join(sm.STATES, name + suffix + ".st"))
    print(name, f"{time.time()-t:.0f}s", flush=True)
    if name == last:
        break
