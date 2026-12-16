"""v1.4 bench: DllSequence player objects and frame counters over time, original or --patch.
Hooks the player update's first instruction (file 0x13EE0 `push`, DllSequence loaded at 0x6F3000)
with a b to a bench cave that records r4.. (seq = r0) and the counter [[seq+0xC]+0x2D8] and the
step r1 into the BSS-tail ring; prints per seq object first/last VBlank, calls, counter range.

    .venv/bin/python games3ds/oras/notes/seqctr14.py <state> <vblanks> [--patch]
"""
import collections
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import emu14  # noqa: E402
import patch60 as P10  # noqa: E402
from nopbisect import cro_alias  # noqa: E402

RING, CAVE, BASE = 0x006AE700, 0x005EBF80, 0x006F3000
st, n = sys.argv[1], int(sys.argv[2])
emu = emu14.new_emu14()
emu.run(1)
emu.load_state(st)
if "--patch" in sys.argv:
    from ab14 import apply14
    apply14(emu, bases={"DllSequence.cro": BASE, "DllSangoIntro.cro": 0x718000})
fn = BASE + 0x13EE0
orig = emu.read(fn)
assert orig == 0xE92D47F0, hex(orig)
src = f"""
    push  {{r2, r3}}
    ldr   r2, ={RING:#x}
    ldr   r3, [r2]
    add   r3, r3, #1
    and   r3, r3, #0x3F
    str   r3, [r2]
    add   r3, r2, r3, lsl #4
    str   r0, [r3]
    str   r1, [r3, #4]
    ldr   r2, [r0, #12]
    str   r2, [r3, #8]
    ldr   r2, [r2, #0x2D8]
    str   r2, [r3, #12]
    pop   {{r2, r3}}
    .word {orig:#x}
    b     {fn + 4:#x}
"""
for a, w in P10.assemble(CAVE, src).items():
    emu.write(a, w, 4)
emu.write(fn + cro_alias(emu, fn), P10.branch(0xEA000000, fn, CAVE), 4)
emu.write(RING, 0, 4)
seen = collections.OrderedDict()
for f in range(n):
    emu.step(None)
    c = emu.read(RING)
    for j in range(1, c + 1):
        seq, step, obj, ctr = (emu.read(RING + 16 * j + 4 * x) for x in range(4))
        s = seen.setdefault((seq, obj), [f, f, 0, ctr, ctr, step])
        s[1], s[2], s[4] = f, s[2] + 1, ctr
    emu.write(RING, 0, 4)
for (seq, obj), (a, b, c, c0, c1, step) in seen.items():
    print(f"seq {seq:08X} ctr@{obj + 0x2D8:08X} VBlanks {a}-{b} calls {c} counter {c0}->{c1} step {step}")
