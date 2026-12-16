"""Per-glyph log of the text layout function (IE1 0xAB7D24 / IE2 0xA1F408) at its draw step, after the slot
position is final (IE1 0xAB85D0 / IE2 0xA1FCB4, `ldrb ip, [r5, #0x20]`).

    .venv/bin/python games3ds/ie123/notes/glyphlog.py <state> "<KEYS*n,...>" [--ie2] [--old] [--from N] [--patch] [--shot out.png]

Per glyph: VBlank, the two char bytes, layout x/y (r6/r8), advance sl, slot index [sp+0x38], slot columns
[sp+0x44], draw x/y passed to the sprite (r3, [sp+4]), font [r5+0x24], marker [sp+0xA4] (v3.2's r2 mode: -1 variable,
-2 fixed 8, -4 ...). Ring of 64 records in the free tail of the last bss page, drained every VBlank.
Env W="0xADDR=0xWORD,..." writes extra words after the state is loaded.
"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import hook  # noqa: E402

IE2 = "--ie2" in sys.argv
if IE2:
    os.environ["CRO"] = "2"
SITE = 0xA1FCB4 if IE2 else 0xAB85D0
IDX, REC, N, CAVE = 0x42F600, 0x42F610, 64, 0x235000   # cave in dead code.bin (patch60 POOL): not in the ring's page (JIT)
cave = hook.assemble(CAVE, f"""
    push {{r0, r1, r2, ip}}
    ldr ip, ={IDX:#x}
    ldr r0, [ip]
    add r1, r0, #1
    str r1, [ip]
    and r0, r0, #{N - 1}
    add ip, ip, #0x10
    add ip, ip, r0, lsl #5
    ldrb r0, [r4]
    ldrb r1, [r4, #1]
    orr r0, r0, r1, lsl #8
    str r0, [ip]
    str r6, [ip, #4]
    str r8, [ip, #8]
    str sl, [ip, #12]
    ldr r0, [sp, #0x10 + 0x38]
    ldr r1, [sp, #0x10 + 0x44]
    orr r0, r0, r1, lsl #16
    str r0, [ip, #16]
    str r3, [ip, #20]
    ldr r0, [sp, #0x10 + 4]
    str r0, [ip, #24]
    ldr r0, [r5, #0x24]
    ldr r1, [sp, #0x10 + 0xA4]
    and r1, r1, #0xFF
    orr r0, r0, r1, lsl #8
    str r0, [ip, #28]
    pop {{r0, r1, r2, ip}}
    ldrb ip, [r5, #0x20]
    ldr pc, ={SITE + 4:#x}
    .ltorg""")
assert max(cave) < 0x235B1C
args = [a for i, a in enumerate(sys.argv[1:], 1) if not a.startswith("--") and sys.argv[i - 1] not in ("--from", "--shot")]
st, script = args[0], args[1]
FROM = int(sys.argv[sys.argv.index("--from") + 1]) if "--from" in sys.argv else 0
words = {}
if "--patch" in sys.argv:   # the current sources' words over the state's (built mod) words; assembled before the
    if IE2:                 # core starts (hook.assemble forks)
        import ie2_match
        words = ie2_match.bench_patches()
    else:
        import patch60
        words = patch60.patches()
from ie import make_emu  # noqa: E402
emu = make_emu(st, new3ds="--old" not in sys.argv)
for kv in filter(None, os.environ.get("W", "").split(",")):
    a_, v_ = (int(x, 0) for x in kv.split("=")); emu.write(a_, v_, 4)
if "--patch" in sys.argv:
    for a, (o, w) in words.items():
        if emu.host(a):
            emu.write(a, w, 4)
for a in range(IDX, REC + 32 * N, 4):
    emu.write(a, 0, 4)
for a, v in cave.items():
    emu.write(a, v, 4)
orig = emu.read(SITE)
assert orig == 0xE5D5C020, hex(orig)
emu.write(SITE, hook.branch(0xEA000000, SITE, CAVE), 4)
seq = []
for step in script.split(","):
    k, m = step.rsplit("*", 1)
    seq += [None if k == "-" else k] * int(m)
last = 0


def s32(v):
    return v - (1 << 32) if v & 0x80000000 else v


def ch(c):
    lo, hi = c & 0xFF, c >> 8
    if 0x20 <= lo < 0x7F:
        return chr(lo)
    try:
        return bytes([lo, hi]).decode("cp932")
    except Exception:
        return f"<{lo:02X}{hi:02X}>"


SHOT = sys.argv[sys.argv.index("--shot") + 1] if "--shot" in sys.argv else None
for f, k in enumerate(seq):
    emu.step(k)
    if os.environ.get("TRACE"): print("f", f, emu.read(IDX), file=sys.stderr, flush=True)
    idx = emu.read(IDX)
    if idx - last > N:
        print(f"[{f}] lost {idx - last - N} records"); last = idx - N
    while last < idx:
        r = [emu.read(REC + 32 * (last % N) + 4 * i) for i in range(8)]
        last += 1
        if f < FROM:
            continue
        mk = r[7] >> 8 & 0xFF
        print(f"{f:5d} {ch(r[0])!s:4} {r[0]:04X} x{s32(r[1]):5d} y{s32(r[2]):4d} sl{s32(r[3]):4d} slot{r[4] & 0xFFFF:3d}/{r[4] >> 16:<3d}"
              f" draw {s32(r[5]):5d},{s32(r[6]):4d} font{r[7] & 0xFF} mk{mk - 256 if mk > 127 else mk}")
if SHOT:
    emu.screenshot(SHOT)
