"""Drive the game from a state with a key script and save a screenshot (and optionally a state).
Usage: nav.py <in-state|boot> <out-name> "<step> <step> ..."
  step = KEYS:frames (held, e.g. A:4, A+B:10, RIGHT:60), w:frames (nothing held),
         S=x,y:frames (circle pad), shot (screenshot now), cad:frames (print cadence)
Writes out/sm3dl/shots/<out-name>.png; saves games3ds/sm3dl/states/<out-name>.st if out-name ends in '!'.
"""
import os, sys, time
sys.path.insert(0, os.path.dirname(__file__))
import sm
src, name, script = sys.argv[1], sys.argv[2], sys.argv[3]
save = name.endswith("!")
name = name.rstrip("!")
emu = sm.make_emu(None if src == "boot" else os.path.join(sm.STATES, src + ".st"))
n = 0
t = time.time()
for step in script.split():
    if step == "shot":
        n += 1
        emu.screenshot(f"{sm.OUT}/shots/{name}_{n}.png")
        continue
    k, f = step.rsplit(":", 1)
    f = int(f)
    if k == "w":
        emu.run(f)
    elif k == "cad":
        print("cadence", sm.cadence(emu, f), "/", f)
    elif k.startswith("S="):
        x, y = map(float, k[2:].split(","))
        emu.stick = (x, y); emu.run(f); emu.stick = (0.0, 0.0)
    else:
        emu.run(f, keys=k)
emu.screenshot(f"{sm.OUT}/shots/{name}.png")
if save:
    emu.save_state(os.path.join(sm.STATES, name + ".st"))
print("done", name, f"{time.time()-t:.0f}s")
