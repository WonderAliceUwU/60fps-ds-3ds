"""v1.4 bench: how often code.bin instructions run. Each site's instruction is replaced by a bl
to a cave (rodata padding 0x5EBF80, bench only) that bumps a per-site u32 counter in the free
BSS page tail (0x6AE700 + 4*i) and re-executes the original instruction (must not be
PC-relative). Prints per-site counts every `every` VBlanks.

    .venv/bin/python games3ds/oras/notes/count14.py <state> <vblanks> <every> <addr>...
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import emu14  # noqa: E402
import patch60 as P10  # noqa: E402

CNT, CAVE = 0x006AE700, 0x005EBF80
st, n, every = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
sites = [int(a, 16) for a in sys.argv[4:]]
emu = emu14.new_emu14()
emu.run(1)
emu.load_state(st)
at = CAVE
for i, s in enumerate(sites):
    orig = emu.read(s)
    src = f"""
    push  {{r0, r1}}
    ldr   r0, ={CNT + 4 * i:#x}
    ldr   r1, [r0]
    add   r1, r1, #1
    str   r1, [r0]
    pop   {{r0, r1}}
    .word {orig:#x}
    bx    lr
"""
    words = P10.assemble(at, src)
    for a, w in words.items():
        emu.write(a, w, 4)
    emu.write(s, P10.branch(0xEB000000, s, at), 4)
    emu.write(CNT + 4 * i, 0, 4)
    at = max(words) + 4
for f in range(n):
    emu.step(None)
    if f % every == every - 1:
        print(f + 1, " ".join(f"{s:x}:{emu.read(CNT + 4 * i)}" for i, s in enumerate(sites)), flush=True)
