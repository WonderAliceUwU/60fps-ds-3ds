"""Check states are clean (limiter instruction original) and save a screenshot of each."""
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "../../../tools"))
from ds import Emu
e = Emu("roms/Pokemon Platinum.nds")
for n in sys.argv[1:]:
    e.load_state(f"games/plat/states/{n}.dst")
    v = e.read(0x02000DC8, "u16")
    e.run(2)
    e.screenshot(f"out/plat_state{n}.png")
    print(n, f"02000DC8={v:04X}", "clean" if v == 0xD106 else "PATCHED")
