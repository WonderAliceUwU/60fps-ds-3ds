"""execwatch.py from power-on: arm the dead-code traps before the first frame and boot to the menu
(catches functions that only run at boot, e.g. static constructors reached through relative tables).

    .venv/bin/python games3ds/ie123/notes/execboot.py <frames> [--exclude a,b] [--a-every N]
"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ie import ROM, OUT, OPTIONS, Emu3DS  # noqa: E402
from execwatch import arm, TRAPHIT  # noqa: E402
a = sys.argv[1:]
n = int(a[0])
ex = set(int(x, 0) for x in a[a.index("--exclude") + 1].split(",")) if "--exclude" in a else set()
every = int(a[a.index("--a-every") + 1]) if "--a-every" in a else 0
emu = Emu3DS(ROM, options=dict(OPTIONS), savedir=os.path.join(OUT, "save"))
c = arm(emu, ex)
for f in range(n):
    emu.step("A" if every and f % every < 4 else None)
    if emu.read(TRAPHIT):
        print(f"boot: HIT function {emu.read(TRAPHIT) - 4:#x} at frame {f}"); break
else:
    print(f"boot: {len(c)} candidates, none ran in {n} frames")
    emu.screenshot(os.path.join(OUT, "execboot.png"))
