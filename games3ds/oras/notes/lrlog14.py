"""v1.4 caller log: hooks a code.bin function's first instruction (any non-PC-relative one) with a
`b` to a cave in the rodata page padding (0x5EBD00, bench only) that appends (lr, r0, r1) to a ring
at 0x6AE700, then prints the distinct callers seen in VBlanks skip..skip+n. The hook is written
right after load_state, before the first step (the JIT keeps blocks it already compiled).

    .venv/bin/python games3ds/oras/notes/lrlog14.py <func hex> <skip> <n> [force]   (env ST=state)
"""
import collections
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import emu14  # noqa: E402
import patch60 as P  # noqa: E402
import patch60_14 as Q  # noqa: E402

fn, skip, n = int(sys.argv[1], 16), int(sys.argv[2]), int(sys.argv[3])
RING, CAVE = 0x006AE700, 0x005EBD00
emu = emu14.new_emu14()
emu.run(1)
emu.load_state(os.environ.get("ST", os.path.join(HERE, "..", "states", "intro14_2000.st")))
orig = emu.read(fn)
src = f"""
    push  {{r2, r3}}
    ldr   r2, ={RING:#x}
    ldr   r3, [r2]
    add   r3, r3, #1
    and   r3, r3, #0x3F
    str   r3, [r2]
    add   r3, r2, r3, lsl #4
    str   lr, [r3]
    str   r0, [r3, #4]
    str   r1, [r3, #8]
    pop   {{r2, r3}}
    .word {orig:#x}
    b     {fn + 4:#x}
"""
for a, w in P.assemble(CAVE, src).items():
    emu.write(a, w, 4)
emu.write(fn, P.branch(0xEA000000, fn, CAVE), 4)
force = "force" in sys.argv


def step():
    if force:
        emu.write(Q.FLAG, 0, 1)
    emu.step(None)


for _ in range(skip):
    step()
c = collections.Counter()
for _ in range(n):
    emu.write(RING, 0)
    step()
    for i in range(1, emu.read(RING) + 1):
        c[tuple(hex(emu.read(RING + 16 * i + k)) for k in (0, 4, 8))] += 1
print(c.most_common(12))
