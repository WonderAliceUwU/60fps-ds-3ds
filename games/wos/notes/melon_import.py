"""Import a melonDS savestate (.mlN) into a DeSmuME state by transplanting RAM.

    .venv/bin/python games/wos/notes/melon_import.py <ml file> <base.dst> <out.dst> [--clean codes.txt]

At the first main-loop limiter call (0x020067BC) of the base state (any clean in-game state; the
level does not need to match), main RAM below 0x023E0000 (the ARM7 area above is kept) and DTCM
are overwritten with the melonDS ones. With --clean, every address written by codes.txt (code
patches, caves, physics table) gets the base state's value back, so the result is a cheats-off
state. Then: an in-flight geometry DMA is marked done and the sound-reply read is stubbed (the
ARM7 sound driver does not survive the transplant): the bench state runs without sound.
melonDS layout (v13): main RAM at file offset 0x24; CP15 section = header, 3 words, ITCM 32K,
DTCM 16K. If melonDS saved while another thread ran (sp outside DTCM), the ARM9 registers are
taken from the melonDS state too (forced with --regs). Experimental: --all (copy up to 0x02400000), --arm7 (also ARM7 WRAM), --raw (no fixes).
"""
import os
import struct
import sys

ROOT = os.path.abspath(__file__ + "/../../../..")
sys.path.insert(0, ROOT + "/tools")
os.chdir(ROOT)
from ds import Emu  # noqa: E402
from codes import read_codes  # noqa: E402

ml, base, out = sys.argv[1:4]
clean = sys.argv[sys.argv.index("--clean") + 1] if "--clean" in sys.argv else None
d = open(ml, "rb").read()
assert d[:4] == b"MELN"
ram = d[0x24:0x24 + 0x400000]
# DTCM inside melonDS CP15 section: find it by the section, ITCM (32K) then DTCM (16K)
cp = d.find(b"CP15")
dtcm = d[cp + 0x801C:cp + 0x801C + 0x4000]  # header 16 + 3 words, ITCM 32K, then DTCM 16K
dtcm_base = struct.unpack_from("<I", d, cp + 0x14)[0] & 0xFFFFF000

emu = Emu("roms/Spider-Man - Web of Shadows.nds")
emu.load_state(base)
end = 0x02400000 if "--all" in sys.argv else 0x023E0000
keep = {}
if clean:
    for a, _ in read_codes(clean):
        a &= 0x0FFFFFFF
        keep[a] = emu.read(a)
done = []


def hook(e):
    if done:
        return
    done.append(1)
    for a in range(0x02000000, end, 4):
        o = a - 0x02000000
        e.mem.write_long(a, struct.unpack_from("<I", ram, o)[0])
    for o in range(0, 0x4000 if "--no-dtcm" not in sys.argv else 0, 4):
        e.mem.write_long(dtcm_base + o, struct.unpack_from("<I", dtcm, o)[0])
    for a, v in keep.items():
        e.write(a, v)
    # The ARM7 sound driver does not survive the transplant: the ARM9 then blocks in
    # SND_RecvCommandReply (0x02100AD0) waiting for ARM7 replies. Bench-only fix, written into the
    # state (so original and patch runs both have it, and it is not part of the cheats): the
    # "finished command tag" read (0x02101244) answers "ARM7 finished everything already" =
    # replies received (ctl+4) + commands in flight (ctl+0x1C). The game runs without sound.
    for a, v in zip(range(0x02101244, 0x02101264, 4),
                    [0xE59F0014, 0xE5901004, 0xE590201C, 0xE3520000, 0xC0811002, 0xE1A00001,
                     0xE12FFF1E, 0x0214C2C0]):
        e.write(a, v)
    # If melonDS saved while the OS idle thread was running (main thread blocked, e.g. waiting
    # for VBlank; its stack is then in main RAM, not DTCM), the RAM says "current thread = idle":
    # resuming on the base state's main thread crashes at the next thread switch. Resume where
    # melonDS was instead: ARM9 r0-r14 and pc from its ARM9 section (melonDS pc = address + 8).
    i9 = d.find(b"ARM9")
    w = struct.unpack_from("<22I", d, i9 + 4)
    if (w[18] & 0xFFFFC000) != dtcm_base or "--regs" in sys.argv:
        r = e.mem.register_arm9
        for k in range(15):
            setattr(r, "r%d" % k, w[5 + k])
        r.pc = w[20] - 4
        print("melonDS saved outside the main thread: resuming at", hex(w[20] - 8))
    if "--raw" in sys.argv:
        return
    # A melonDS state can be saved while an async geometry DMA is in flight. Its completion IRQ
    # never comes here, so mark it done: busy flag 0x0214C27C (polled at 0x020FFEE0) and the
    # flag its callback 0x01FFBF7C clears, 0x027E0AD0 (polled at 0x01FFBF68).
    e.write(0x0214C27C, 0)
    e.write(0x027E0AD0, 0)


emu.on_exec(0x020067BC, hook)
for _ in range(10):
    if done:
        break
    emu.run(1)
emu.on_exec(0x020067BC, None)
print("ram copied up to", hex(end), "clean" if clean else "as is", "hooked" if done else "NOT HOOKED")
emu.save_state(out)

# ARM7 WRAM (64K, melonDS NDSG section after 16 MB main RAM and 32K shared WRAM) goes straight into
# the .dst: the ARM9 bus can't write it. The ARM7 CPU state is kept from the base state: in every
# state seen it is halted at the same idle point (0x038036C0), so its stack matches.
import lzma  # noqa: E402
if "--arm7" not in sys.argv:
    raise SystemExit(0)
w7 = d[0x24 + 0x1000000 + 0x8000:][:0x10000]
raw = bytearray(lzma.open(out + ".xz").read())
tag = raw.find(b"M7WI")
assert struct.unpack_from("<II", raw, tag + 4) == (1, 0x10000)
raw[tag + 12:tag + 12 + 0x10000] = w7
with lzma.open(out + ".xz", "wb", preset=6) as f:
    f.write(raw)
print("ARM7 WRAM copied")
