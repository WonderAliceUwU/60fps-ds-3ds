"""v1.4 new-game intro: original vs patch60_14 (incl. DllSequence/DllSangoIntro hooks and the VBL
heartbeat; no flag writes: the patch must force 60 Hz by itself). Same state, same inputs (A for
2 VBlanks every 40, like bootnew14.py). Every `every` VBlanks prints the DllSequence frame counter
(found from the state's seq object), the 60 Hz flag, and saves a screenshot; `cmp` mode prints
the mean pixel difference orig vs patch per checkpoint.

    .venv/bin/python games3ds/oras/notes/t_intro14.py <orig|patch|force> <state> <vblanks> [every]
    .venv/bin/python games3ds/oras/notes/t_intro14.py cmp <vblanks> [every]
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
sys.path.insert(0, HERE)
SHOTS = os.path.join(ROOT, "out", "oras14", "shots")
BASES = {"DllSequence.cro": 0x006F3000, "DllSangoIntro.cro": 0x00718000}   # in intro14_*.st
COUNTER = 0x08251AF0   # [[seq+0xC]+0x2D8] in intro14_2000.st (seq 0x0824FFB0)

if sys.argv[1] == "cmp":
    from PIL import Image, ImageChops, ImageStat
    n, every = int(sys.argv[2]), int(sys.argv[3]) if len(sys.argv) > 3 else 100
    for f in range(every, n + 1, every):
        a = Image.open(os.path.join(SHOTS, f"intro_orig_{f}.png")).convert("L")
        b = Image.open(os.path.join(SHOTS, f"intro_patch_{f}.png")).convert("L")
        print(f, "diff", round(ImageStat.Stat(ImageChops.difference(a, b)).mean[0], 2))
    sys.exit()

import emu14  # noqa: E402
import patch60_14 as Q  # noqa: E402
mode, st, n = sys.argv[1], sys.argv[2], int(sys.argv[3])
every = int(sys.argv[4]) if len(sys.argv) > 4 else 100
emu = emu14.new_emu14()
emu.run(1)
emu.load_state(st)
if mode == "patch":
    from ab14 import apply14
    excl = set(os.environ.get("EXCL", "").split(","))
    done, _ = apply14(emu, [h for h in Q.HOOKS if h not in excl], bases=BASES)
    print("hooks", len(done), "seq/intro:", [d for d in done if d.startswith(("SQ", "I"))])
flags = []
for f in range(n):
    if mode == "force":  # plain forced 60 Hz, no hooks (Reshiban-style), for comparison
        emu.write(Q.FLAG, 0, 1)
    emu.step(None if os.environ.get("NOA") else ("A" if f % 40 < 2 else None))
    flags.append(emu.read(Q.FLAG, "u8"))
    if f % every == every - 1:
        emu.screenshot(os.path.join(SHOTS, f"intro_{mode}{os.environ.get('TAG', '')}_{f + 1}.png"))
        print(f + 1, "counter", emu.read(COUNTER), "60Hz VBlanks", flags.count(0), flush=True)
        flags = []
