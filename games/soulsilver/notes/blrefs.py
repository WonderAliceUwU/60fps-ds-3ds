"""Thumb bl/blx callers of a target in extracted binaries.   blrefs.py <target> [files...]"""
import sys, os
R = os.path.join(os.path.dirname(__file__), "../../../out/soulsilver")
m = {l.split()[0]: int(l.split()[1], 16) for l in open(f"{R}/map.txt")}
t = int(sys.argv[1], 16)
for f in sys.argv[2:] or ["arm9.bin"]:
    b = open(f"{R}/{f}", "rb").read(); base = m[f]
    for i in range(0, len(b) - 3, 2):
        h1 = int.from_bytes(b[i:i+2], "little"); h2 = int.from_bytes(b[i+2:i+4], "little")
        if (h1 & 0xF800) == 0xF000 and (h2 & 0xE800) == 0xE800:
            off = ((h1 & 0x7FF) << 12) | ((h2 & 0x7FF) << 1)
            if off & 0x400000: off -= 0x800000
            pc = base + i + 4 + off
            if (h2 & 0xF800) == 0xE800: pc &= ~3
            if pc == t or pc == t & ~3 and (h2 & 0xF800) == 0xE800:
                print(f, hex(base + i))
