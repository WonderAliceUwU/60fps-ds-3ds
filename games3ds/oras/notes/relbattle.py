"""Battle check of the public release: from battle_turn.st, write only what code.ips carries (caves +
code.bin hooks), then run the release cheat every VBlank (relcheck.run_cheat) and measure the turn
length with turnlen's indicators. Expect the CRO hooks in place, flag 0 and ~866-875 VBlanks.

    .venv/bin/python games3ds/oras/notes/relbattle.py [frames]
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
sys.path[:0] = [HERE, os.path.join(ROOT, "games3ds", "tools")]
from emu3ds import Emu3DS  # noqa: E402
import patch60 as P  # noqa: E402
from relcheck import CHEAT, parse, run_cheat  # noqa: E402
from turnlen import IND  # noqa: E402

frames = int(sys.argv[1]) if len(sys.argv) > 1 else 1100
emu = Emu3DS(os.path.join(ROOT, "roms", "Pokemon Omega Ruby.3ds"))
emu.run(1)
emu.load_state(os.path.join(ROOT, "games3ds", "oras", "states", "battle_turn.st"))
caves, hooks = P.layout()
for a, w in caves.items():
    emu.write(a, w, 4)
for n, (a, o, w) in hooks.items():
    if not P.CRO_LO <= a < P.CRO_HI:
        emu.write(a, w, 4)
codes = parse(CHEAT)
end = None
for f in range(1, frames + 1):
    run_cheat(emu, codes)
    if f == 2:
        cro = [n for n, (a, o, w) in hooks.items() if P.CRO_LO <= a < P.CRO_HI]
        ok = [n for n in cro if emu.read(hooks[n][0]) == hooks[n][2]]
        print("battle CRO hooks in place:", ",".join(ok), "flag", emu.read(P.FLAG, "u8"))
    emu.step(None)
    if f > 60 and all(emu.read(a) == v for a, v in IND.items()):
        end = f
        break
print("TURN", end)
