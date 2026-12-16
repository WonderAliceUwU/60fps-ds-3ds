"""Cold boot with a mod save dir (out/sm3dl/<save>/Azahar/load/mods/...) to the title screen, measure.
Usage: bootmod.py <save> [state-name]   (state saved to games3ds/sm3dl/states/<state-name>.st)"""
import os, sys, time
sys.path.insert(0, os.path.dirname(__file__))
import sm
save = sys.argv[1]
t = time.time()
emu = sm.make_emu(save=save)
emu.run(1800)
for k, f in [("A", 4), (None, 120), ("A", 4), (None, 120), ("B", 4), (None, 200), ("A", 4), (None, 200),
             ("A", 6), (None, 200), ("A", 6), (None, 300), ("A", 6), (None, 300)]:
    emu.run(f, keys=k)
emu.screenshot(f"{sm.OUT}/shots/bootmod_{save}.png")
print(save, "title cadence", sm.cadence(emu, 300), "/ 300", f"{time.time()-t:.0f}s")
print("work area 0x432000:", [hex(emu.read(0x432000 + 4 * i)) for i in range(4)])
if len(sys.argv) > 2:
    emu.save_state(os.path.join(sm.STATES, sys.argv[2] + ".st"))
