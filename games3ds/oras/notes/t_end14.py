"""v1.4 battle end: original 30 Hz vs patch60_14, from states/battle14.st with A pressed every
40 VBlanks after the intro (wild Zigzagoon: one attack faints it, then EXP and back to the
field). Prints the VBlank where DllBattle leaves the CRO list and where DllField is back, so an
early end (Schlemmes' patch ended battles after a move) or a slow one shows as a big difference.
A presses quantize phases to 40 VBlanks, so +-40 means one press earlier/later.

    .venv/bin/python games3ds/oras/notes/t_end14.py <orig|patch> [vblanks]
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
sys.path.insert(0, HERE)
import emu14  # noqa: E402
from cros14 import loaded  # noqa: E402

mode = sys.argv[1]
n = int(sys.argv[2]) if len(sys.argv) > 2 else 2400
plan = [None] * 330 + ([("A")] * 2 + [None] * 38) * 60
emu = emu14.new_emu14()
emu.run(1)
emu.load_state(os.path.join(ROOT, "games3ds", "oras", "states", "battle14.st"))
if mode == "patch":
    from ab14 import apply14
    import patch60_14 as Q
    excl = set(os.environ.get("EXCL", "").split(","))
    print("hooks", len(apply14(emu, [h for h in Q.HOOKS if h not in excl])[0]))
gone = field = None
for f in range(n):
    emu.step(plan[f] if f < len(plan) else None)
    if f % 10 == 9:
        c = loaded(emu)
        if gone is None and "DllBattle.cro" not in c:
            gone = f + 1
        if gone is not None and "DllField.cro" in c:
            field = f + 1
            break
print(mode, "DllBattle gone at", gone, "field at", field)
