"""Who called a helper just before a watched write? Debug hook: helper entry stores lr in
0x431F00, watched together with the target; the lr written right before a target write is
the caller. callers.py <state|.cst> <helper> "<displaced instr>" <target> <size> "<pre>" "<steps>"
(.cst = loaded as the original game, see ab60.load)."""
import os, sys
sys.path.insert(0, os.path.dirname(__file__))
import sm, ab60, tabreads_steps as T

st, helper, disp, target, size, pre, script = sys.argv[1:8]
helper, target, size = int(helper, 16), int(target, 16), int(size, 16)
emu = ab60.load(st, bool(os.environ.get("PATCHED")), debug=True)
CAVE = 0x3A1F00
sm.apply(emu, sm.assemble(CAVE, f"ldr ip, slot\nstr lr, [ip]\n{disp}\nb 0x{helper + 4:X}\nslot: .word 0x431F00"))
sm.apply(emu, sm.assemble(helper, f"b 0x{CAVE:X}"))
for k in T.steps(emu, pre):
    emu.step(k)
emu.watch_add(0x431F00, 4)
emu.watch_add(target, size)
last = None
from collections import Counter
c = Counter()
n = 0
for k in T.steps(emu, script):
    emu.step(k); n += 1
    for kind, sz, v, va, pc, lr in emu.watch_hits():
        if va == 0x431F00:
            last = v
        elif kind == "W":
            c[(hex(last or 0), hex(va))] += 1
            print(n, hex(va), hex(v), "caller", hex(last or 0))
print(c)
