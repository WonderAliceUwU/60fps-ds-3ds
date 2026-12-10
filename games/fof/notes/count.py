"""Count executions of addresses over N frames, original and patch. count.py state frames addr..."""
import sys
sys.path.insert(0, "tools")
from ds import Emu
from codes import read_codes
e = Emu("roms/Spider-Man Friend or Foe.nds")
st, n, addrs = sys.argv[1], int(sys.argv[2]), [int(a, 16) for a in sys.argv[3:]]
for label in ("orig", "patch"):
    e.load_state(st); e.set_codes(read_codes("games/fof/codes.txt") if label == "patch" else [])
    c = {a: 0 for a in addrs}
    for a in addrs:
        e.on_exec(a, (lambda a: lambda em: c.__setitem__(a, c[a] + 1))(a))
    e.run(n)
    for a in addrs: e.on_exec(a, None)
    print(label, {f"{a:08X}": v for a, v in c.items()})
