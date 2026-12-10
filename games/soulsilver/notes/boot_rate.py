"""Boot with codes.txt applied as delivered (guarded parts, block writes) from power-on (guarded parts), press A/START now and then: steps per second
and whether the 60 flag was ever set.   boot_rate.py <frames>"""
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "../../../tools"))
from ds import Emu
from codes import read_groups, split_groups, chunked, load_game
e = Emu("roms/Pokemon SoulSilver.nds")
m, x = split_groups(read_groups("games/soulsilver/codes.txt")); g = load_game("games/soulsilver")
e.set_codes([c for p in chunked([c for _, cs in m for c in cs], g["guard"], g.get("blocks")) for c in p])
n = [0]; e.on_exec(0x02000E28, lambda em: n.__setitem__(0, n[0] + 1))
out = []; flag = 0
for s in range(int(sys.argv[1]) // 60):
    n[0] = 0
    e.run(60, inputs=[(10, 4, "START" if s % 4 == 0 else "A")])
    flag |= e.read(0x023DF0F0, "u8"); out.append(n[0])
e.screenshot("out/soulsilver_boot.png")
print(" ".join(map(str, out)), "| flag ever set:", bool(flag))
