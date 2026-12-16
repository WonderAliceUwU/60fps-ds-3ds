"""v1.4 bench: which battle view tasks run, VBlank by VBlank (original, or --patch).
Hooks the task runner's `blx r2` (TASK site 0x3A7980) with a bl to a logging cave in rodata
padding (0x5EBF80, bench only) that appends r2 (task fn) to a ring in the free BSS page tail
(0x6AE700), then tail-calls r2 (or, with --patch, jumps to the patch's TASK cave: the log then
counts every call, run or skipped). Prints per task fn: first/last VBlank and call count.

    .venv/bin/python games3ds/oras/notes/tasklog14.py <state> <vblanks> [keys spec] [--patch]
"""
import collections
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import emu14  # noqa: E402
import patch60 as P10  # noqa: E402

RING, CAVE, SITE = 0x006AE700, 0x005EBF80, 0x003A7980


def bl_target(addr, word):
    off = word & 0xFFFFFF
    return addr + 8 + ((off - (1 << 24) if off & 0x800000 else off) << 2)


args = [a for a in sys.argv[1:] if not a.startswith("--")]
patch = "--patch" in sys.argv
st, n = args[0], int(args[1])
plan = []
for part in (args[2].split(",") if len(args) > 2 else []):
    k, c = part.split("*")
    plan += [None if k == "NONE" else k] * int(c)
emu = emu14.new_emu14()
emu.run(1)
emu.load_state(st)
assert emu.read(SITE) == 0xE12FFF32
tail = "bx    r2"
if patch:
    import patch60_14 as Q
    from ab14 import apply14
    excl = set(os.environ.get("EXCL", "").split(","))
    names = [n for n in Q.HOOKS if n not in excl]
    apply14(emu, names)
    if "TASK" in Q.HOOKS:  # builds with the TASK hook: chain to its cave
        tail = "b     %#x" % bl_target(SITE, Q.layout(names)[1]["TASK"][2])
src = f"""
    push  {{r0, r1}}
    ldr   r0, ={RING:#x}
    ldr   r1, [r0]
    add   r1, r1, #1
    and   r1, r1, #0xFF
    str   r1, [r0]
    str   r2, [r0, r1, lsl #2]
    pop   {{r0, r1}}
    {tail}
"""
for a, w in P10.assemble(CAVE, src).items():
    emu.write(a, w, 4)
emu.write(SITE, P10.branch(0xEB000000, SITE, CAVE), 4)
emu.write(RING, 0, 4)
seen = collections.OrderedDict()
for f in range(n):
    if patch and not hasattr(Q, "CODE_ENABLER"):  # builds before VBL's own enabler: emulate the cheat
        emu.write(Q.FLAG, 0, 1)
    emu.step(plan[f] if f < len(plan) else None)
    k = emu.read(RING)
    for j in range(1, k + 1):
        fn = emu.read(RING + 4 * j)
        s = seen.setdefault(fn, [f, f, 0])
        s[1] = f
        s[2] += 1
    emu.write(RING, 0, 4)
for fn, (a, b, c) in seen.items():
    print(f"task {fn:08X} VBlanks {a}-{b} calls {c}")
