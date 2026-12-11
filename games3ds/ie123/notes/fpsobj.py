"""Find cSysFPS objects (vtable 0x292068) in RAM and dump their first words over a few frames."""
import os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
sys.path.insert(0, os.path.join(ROOT, "games3ds", "tools")); sys.path.insert(0, os.path.dirname(__file__))
import numpy as np
from emu3ds import Emu3DS
from heap import Heap
emu = Emu3DS(os.path.join(ROOT, "roms", "Inazuma Eleven 1-2-3.3ds"), savedir=os.path.join(ROOT, "out", "ie123", "save"))
emu.run(1); emu.load_state(sys.argv[1])
objs = []
for lo, hi in ((0x08000000, 0x10000000), (0x14000000, 0x1C000000)):
    h = Heap(emu, lo, hi); a = h.snap()
    objs += [int(h.addr(i)) for i in np.nonzero(a == 0x292068)[0]]
print("objects", [hex(o) for o in objs])
for f in range(6):
    for o in objs:
        w = np.frombuffer(emu.read_bytes(o, 0x40), dtype=np.uint32)
        print(f, hex(o), " ".join(f"{x:08x}" for x in w))
    emu.run(1)
