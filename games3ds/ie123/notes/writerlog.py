"""Per-glyph log of code.bin's text writer (0x206654: menus, the Pasion/Amistad box, ...) at its draw call 0x206700.

    .venv/bin/python games3ds/ie123/notes/writerlog.py <state> [frames]
Per glyph: char (UTF-16), glyph metrics from GetGlyph ([sp+4] left, [sp+5] glyphW, [sp+6] charW), fixed-width flag
[writer+0x48] and cell [writer+0x38], scale [writer+0x24], pen [writer+0x2C] and the draw x (s0), advance (s16). Ring of 64 in the
bss tail, cave in the dead code.bin POOL (see glyphlog.py).
"""
import os, sys, struct
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import hook  # noqa: E402
IDX, REC, N, CAVE, SITE = 0x42F600, 0x42F610, 64, 0x235000, 0x206700
cave = hook.assemble(CAVE, f"""
    push {{r0-r3, ip}}
    ldr ip, ={IDX:#x}
    ldr r0, [ip]
    add r1, r0, #1
    str r1, [ip]
    and r0, r0, #{N - 1}
    add ip, ip, #0x10
    add ip, ip, r0, lsl #5
    str r5, [ip]
    ldr r0, [sp, #0x14 + 4]
    str r0, [ip, #4]
    ldrb r0, [r4, #0x48]
    str r0, [ip, #8]
    ldr r0, [r4, #0x38]
    str r0, [ip, #12]
    ldr r0, [r4, #0x24]
    str r0, [ip, #16]
    ldr r0, [r4, #0x2C]
    str r0, [ip, #20]
    vmov r0, s0
    str r0, [ip, #24]
    vmov r0, s16
    str r0, [ip, #28]
    pop {{r0-r3, ip}}
    bl 0x206080
    b {SITE + 4:#x}
    .ltorg""")
from ie import make_emu  # noqa: E402
emu = make_emu(sys.argv[1])
n = int(sys.argv[2]) if len(sys.argv) > 2 else 1
for a in range(IDX, REC + 32 * N, 4):
    emu.write(a, 0, 4)
for a, v in cave.items():
    emu.write(a, v, 4)
assert emu.read(SITE) >> 24 == 0xEB
emu.write(SITE, hook.branch(0xEA000000, SITE, CAVE), 4)
emu.step(None)
emu.write(IDX, 0, 4)
f = lambda v: struct.unpack("<f", struct.pack("<I", v))[0]  # noqa: E731
for _ in range(n):
    emu.step(None)
idx = min(emu.read(IDX), N)
for k in range(idx):
    r = [emu.read(REC + 32 * k + 4 * i) for i in range(8)]
    l, gw, cw = struct.unpack("<bBB", struct.pack("<I", r[1])[:3])
    print(f"{r[0]:#06x} {chr(r[0])} left{l:3d} glyphW{gw:3d} charW{cw:3d} fixed{r[2]} cell{f(r[3]):6.2f} "
          f"scale{f(r[4]):5.2f} pen{f(r[5]):7.2f} x{f(r[6]):7.2f} adv{f(r[7]):6.2f}")
