"""v1.4 bench: which DllSequence command vfuncs run (per-update `blx r1` at player+0x14030,
start +0x14020, end +0x14050, past +0x14004), from a state where DllSequence is loaded at `base`.
Logs (site, fn) through a cave in rodata padding (bench only) into a ring in the BSS page tail.

    .venv/bin/python games3ds/oras/notes/seqlog14.py <state> <vblanks> [base=0x6F3000]
"""
import collections
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import emu14  # noqa: E402
import patch60 as P10  # noqa: E402
from nopbisect import cro_alias  # noqa: E402

RING, CAVE = 0x006AE700, 0x005EBC40
SITES = {"past": 0x14004, "start": 0x14020, "update": 0x14030, "end": 0x14050}
st, n = sys.argv[1], int(sys.argv[2])
base = int(sys.argv[3], 16) if len(sys.argv) > 3 else 0x6F3000
emu = emu14.new_emu14()
emu.run(1)
emu.load_state(st)
alias = cro_alias(emu, base + 0x14000)
at = CAVE
for k, (name, off) in enumerate(SITES.items()):
    site = base + off
    assert emu.read(site) == 0xE12FFF31, hex(emu.read(site))
    src = f"""
    push  {{r2, r3}}
    ldr   r2, ={RING:#x}
    ldr   r3, [r2]
    add   r3, r3, #1
    and   r3, r3, #0x7F
    str   r3, [r2]
    add   r3, r2, r3, lsl #3
    str   r1, [r3]
    mov   r2, #{k}
    str   r2, [r3, #4]
    pop   {{r2, r3}}
    bx    r1
"""
    words = P10.assemble(at, src)
    for a, w in words.items():
        emu.write(a, w, 4)
    emu.write(site + alias, P10.branch(0xEB000000, site, at), 4)
    at = max(words) + 4
emu.write(RING, 0, 4)
names = list(SITES)
seen = collections.OrderedDict()
for f in range(n):
    emu.step(None)
    c = emu.read(RING)
    for j in range(1, c + 1):
        fn, k = emu.read(RING + 8 * j), emu.read(RING + 8 * j + 4)
        s = seen.setdefault((names[k], fn - base), [f, f, 0])
        s[1] = f
        s[2] += 1
    emu.write(RING, 0, 4)
for (name, off), (a, b, c) in seen.items():
    print(f"{name:6s} DllSequence+{off:#07x} VBlanks {a}-{b} calls {c}")
