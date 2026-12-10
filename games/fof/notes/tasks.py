"""List scheduler tasks: addr, vtable, update vfunc (+8), priority (+0xC), mask (+0x20), period (+0x18)."""
import sys
sys.path.insert(0, "tools")
from ds import Emu
e = Emu("roms/Spider-Man Friend or Foe.nds"); e.load_state(sys.argv[1] if len(sys.argv) > 1 else "games/fof/states/1.dst")
e.run(3)
t = e.read(0x0210E1C4 + 4)
while t:
    vt = e.read(t)
    print(f"{t:08X} vt {vt:08X} upd {e.read(vt + 8):08X} prio {e.read(t + 0xC)} mask {e.read(t + 0x20):X} period {e.read(t + 0x18)} cost {e.read(t + 0x14)} off24 {e.read(t+0x24,'u8')}")
    t = e.read(t + 8)
