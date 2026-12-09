"""Assemble ARM patches into AR codes and disassemble the game's RAM.

    python tools/asm.py asm 020067BC "bl 0x023706C0"
    python tools/asm.py asm 02370400 "ldr r1,[r5]; asr r1,r1,#1; bx lr"
    python tools/asm.py asm 02370400 -f games/x/caves/ct.s      # .s file
    python tools/asm.py dis games/<game> 020067B0 16 [--state states/1.dst] [--thumb]
    python tools/asm.py dis games/<game> 020067B0 16 --patch     # with codes.txt applied

`asm` prints "ADDRESS VALUE" lines ready to paste into codes.txt. ARM by default; put
".thumb" at the start for Thumb (codes still come out as 32-bit words; padded with nop
if the length is not a multiple of 4).

`dis` boots the ROM, loads the state (if given) and disassembles real RAM, with overlays
already loaded, which is what the game actually runs.
"""
from __future__ import annotations

import os
import subprocess
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BIN = "/opt/homebrew/bin/arm-none-eabi-"


def assemble(addr: int, source: str):
    src = source.replace(";", "\n")
    with tempfile.TemporaryDirectory() as d:
        s, o, elf, b = (os.path.join(d, n) for n in ("p.s", "p.o", "p.elf", "p.bin"))
        open(s, "w").write(".syntax unified\n.arm\n.global _start\n_start:\n" + src + "\n")
        for cmd in ([BIN + "as", "-mcpu=arm946e-s", "-o", o, s],
                    [BIN + "ld", "-Ttext=0x%08X" % addr, "-e", "_start", "-o", elf, o],
                    [BIN + "objcopy", "-O", "binary", "-j", ".text", elf, b]):
            r = subprocess.run(cmd, capture_output=True, text=True)
            if r.returncode:
                raise SystemExit(r.stderr.strip())
        data = open(b, "rb").read()
    if len(data) % 4:
        data += b"\x00\xbf" * ((4 - len(data) % 4) // 2)  # Thumb nop
    return [(addr + i, int.from_bytes(data[i:i + 4], "little")) for i in range(0, len(data), 4)]


def disasm(gdir: str, addr: int, count: int, state=None, thumb=False, patch=False):
    import capstone
    from codes import load_game, read_codes
    from ds import Emu
    g = load_game(gdir)
    emu = Emu(os.path.join(ROOT, g["rom"]))
    if state:
        emu.load_state(os.path.join(gdir, state))
    else:
        emu.run(600)  # no state: let the game boot for 10 s
    if patch:
        emu.set_codes(read_codes(os.path.join(gdir, "codes.txt")))
        emu.step()
    size = 2 if thumb else 4
    data = bytes(emu.read(addr + i, "u8") for i in range(count * size))
    md = capstone.Cs(capstone.CS_ARCH_ARM, capstone.CS_MODE_THUMB if thumb else capstone.CS_MODE_ARM)
    for ins in md.disasm(data, addr):
        word = int.from_bytes(ins.bytes, "little")
        print(f"{ins.address:08X}  {word:0{ins.size * 2}X}  {ins.mnemonic} {ins.op_str}")


def main():
    a = sys.argv[1:]
    if len(a) < 3:
        raise SystemExit(__doc__)
    if a[0] == "asm":
        addr = int(a[1], 16)
        src = open(a[3]).read() if a[2] == "-f" else a[2]
        for ad, v in assemble(addr, src):
            print(f"{ad:08X} {v:08X}")
    elif a[0] == "dis":
        state = a[a.index("--state") + 1] if "--state" in a else None
        disasm(a[1], int(a[2], 16), int(a[3]) if len(a) > 3 and a[3].isdigit() else 16,
               state, "--thumb" in a, "--patch" in a)
    else:
        raise SystemExit(__doc__)


if __name__ == "__main__":
    main()
