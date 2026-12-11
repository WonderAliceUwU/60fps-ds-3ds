"""Bench-only caller log: lrlog.py <state> <func addr> <orig first word> <vblanks before> <vblanks logged> [patch]
Hooks the function's first instruction (must be a `push`) with a `b` to a cave at the end of the
code padding that appends (lr, r0, r1) to a ring in an unused heap page (0x08801000, checked unused
in battle_intro), then re-runs the push. Prints the distinct callers (lr) with counts."""
import sys, collections
ROOT = __import__("os").path.abspath(__file__ + "/../../../..")
sys.path[:0] = [ROOT + "/games3ds/tools", ROOT + "/games3ds/oras/notes"]
from emu3ds import Emu3DS
import patch60
st, fn, orig, pre, n = sys.argv[1], int(sys.argv[2], 16), int(sys.argv[3], 16), int(sys.argv[4]), int(sys.argv[5])
RING, CAVE = 0x08801000, 0x00579F00
src = f"""
    push  {{r2, r3}}
    ldr   r2, =0x{RING:08X}
    ldr   r3, [r2]
    add   r3, r3, #1
    and   r3, r3, #0xFF
    str   r3, [r2]
    add   r3, r2, r3, lsl #4
    str   lr, [r3]
    str   r0, [r3, #4]
    str   r1, [r3, #8]
    pop   {{r2, r3}}
    .word 0x{orig:08X}
    b     0x{fn + 4:08X}
"""
emu = Emu3DS(ROOT + "/roms/Pokemon Omega Ruby.3ds"); emu.run(1)
emu.load_state(ROOT + f"/games3ds/oras/states/{st}.st")
if "patch" in sys.argv[6:]:
    patch60.apply(emu)
for a, w in patch60.assemble(CAVE, src).items():
    emu.write(a, w, 4)
emu.write(fn, patch60.branch(0xEA000000, fn, CAVE), 4)
for f in range(pre):
    if "patch" in sys.argv[6:]: emu.write(0x08C650C1, 0, 1)
    emu.step(None)
emu.write(RING, 0, 4)
calls = collections.Counter()
for f in range(n):
    if "patch" in sys.argv[6:]: emu.write(0x08C650C1, 0, 1)
    emu.step(None)
    k = emu.read(RING)
    for j in range(1, k + 1):
        lr, r0, r1 = (emu.read(RING + 16 * j + 4 * x) for x in range(3))
        calls[(hex(lr), hex(r0))] += 1
    emu.write(RING, 0, 4)
for k, c in calls.most_common(20):
    print(k, c)
