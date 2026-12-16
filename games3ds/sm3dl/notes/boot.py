"""Cold boot: screenshot and top-screen cadence every 300 VBlanks. Usage: boot.py <vblanks> [keysched]"""
import os, sys, time
sys.path.insert(0, os.path.dirname(__file__))
import sm
n = int(sys.argv[1])
emu = sm.make_emu()
t = time.time()
for i in range(0, n, 300):
    c = sm.cadence(emu, 300, keys="A" if (i // 300) % 2 and "mash" in sys.argv else None)
    emu.screenshot(f"{sm.OUT}/shots/boot_{i+300:05d}.png")
    print(i + 300, "new images", c, f"{time.time()-t:.0f}s", flush=True)
