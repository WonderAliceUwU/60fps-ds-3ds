"""v1.4 bench: battle SeqSys commands as they are dispatched (original or --patch).
Hooks code.bin SeqSys::Update's dispatch `blx r3` (0x3C5344, r1 = seq, r2 = parsed command:
+0 type, +4 start, +8 end) with a logging cave in rodata padding (0x5EBF80, bench only) that
appends (seq, type, start, end) to a ring in the free BSS page tail (0x6AE700). Prints one line
per command: VBlank, seq, type, handler (DllBattle table 0x0814D6F4 in battle14.st), start, end.

    .venv/bin/python games3ds/oras/notes/cmdlog14.py <state> <vblanks> [keys spec] [--patch]
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import emu14  # noqa: E402
import patch60 as P10  # noqa: E402

RING, CAVE, SITE = 0x006AE700, 0x005EBF80, 0x003C5344
TABLE = 0x0814D6F4  # DllBattle seq-command handler table (heap, battle14.st)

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
assert emu.read(SITE) == 0xE12FFF33
if patch:
    import patch60_14 as Q
    from ab14 import apply14
    excl = set(os.environ.get("EXCL", "").split(","))
    names = [h for h in Q.HOOKS if h not in excl]
    apply14(emu, names)
tail = "bx    r3"
if patch and "SQDSP" in names:  # chain to the patch's dispatch cave (lr = 0x3C5348 as for it)
    w = Q.layout(names)[1]["SQDSP"][2]
    off = w & 0xFFFFFF
    tail = "b     %#x" % (SITE + 8 + ((off - (1 << 24) if off & 0x800000 else off) << 2))
src = f"""
    push  {{r0, r4, r5}}
    ldr   r0, ={RING:#x}
    ldr   r4, [r0]
    add   r5, r0, #4
    add   r5, r5, r4, lsl #4
    str   r1, [r5]
    ldr   ip, [r2]
    str   ip, [r5, #4]
    ldr   ip, [r2, #4]
    str   ip, [r5, #8]
    ldr   ip, [r2, #8]
    str   ip, [r5, #12]
    add   r4, r4, #1
    and   r4, r4, #0x3F
    str   r4, [r0]
    pop   {{r0, r4, r5}}
    {tail}
"""
for a, w in P10.assemble(CAVE, src).items():
    emu.write(a, w, 4)
emu.write(SITE, P10.branch(0xEB000000, SITE, CAVE), 4)
emu.write(RING, 0, 4)
for f in range(n):
    emu.step(plan[f] if f < len(plan) else None)
    k = emu.read(RING)
    for j in range(k):
        seq, typ, s, e = (emu.read(RING + 4 + 16 * j + 4 * i) for i in range(4))
        h = emu.read(TABLE + 4 * typ) if typ < 205 else 0
        print(f"{f:5d} seq {seq:08X} type {typ:3d} fn {h:08X} {s:5d}..{e:5d}")
    emu.write(RING, 0, 4)
