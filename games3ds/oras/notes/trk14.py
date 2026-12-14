"""v1.4: print the DllSequence counter and some floats every 10 VBlanks, original / forced 60 Hz /
patch60_14 (incl. the cutscene heartbeat), from a state, no input. Used to find what runs 2x in
the new-game intro (truck node 0x08290B28, camera 0x0828F5E0 in intro14_2000.st).

    .venv/bin/python games3ds/oras/notes/trk14.py <orig|force|patch> <state> <vblanks> <addr,addr,...>
env EXCL=hook,... drops hooks in patch mode.
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import emu14  # noqa: E402
import patch60_14 as Q  # noqa: E402

BASES = {"DllSequence.cro": 0x006F3000, "DllSangoIntro.cro": 0x00718000}   # in intro14_*.st
COUNTER = 0x08251AF0
mode, st, n = sys.argv[1], sys.argv[2], int(sys.argv[3])
addrs = [int(x, 16) for x in sys.argv[4].split(",")]
emu = emu14.new_emu14()
emu.run(1)
emu.load_state(st)
if mode == "patch":
    from ab14 import apply14
    excl = set(os.environ.get("EXCL", "").split(","))
    apply14(emu, [h for h in Q.HOOKS if h not in excl], bases=BASES)
for f in range(n):
    if mode == "force":
        emu.write(Q.FLAG, 0, 1)
    emu.step(None)
    if f % 10 == 9:
        print(f + 1, emu.read(COUNTER), " ".join(f"{emu.read(a, 'f32'):8.0f}" for a in addrs), flush=True)
