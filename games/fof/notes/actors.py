"""List objects that run the physics integrator 0x02014100 in a state: addr, vtable, pos."""
import sys
sys.path.insert(0, "tools")
from ds import Emu
e = Emu("roms/Spider-Man Friend or Foe.nds"); e.load_state(sys.argv[1])
objs = {}
e.on_exec(0x02014100, lambda em: objs.setdefault(em.regs()["r0"], 0))
e.run(int(sys.argv[2]) if len(sys.argv) > 2 else 6)
for o in objs:
    print(f"{o:08X} vt {e.read(o):08X} pos {[e.read(o + k, 's32') for k in (0x2C, 0x30, 0x34)]}")
