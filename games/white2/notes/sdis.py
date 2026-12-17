"""Static disassembly of an extracted binary. python sdis.py <game> <addr> <count> [--arm]"""
import os, sys, capstone
R = os.path.abspath(__file__ + "/../../../..")
g, a, n = sys.argv[1], int(sys.argv[2], 16), int(sys.argv[3])
for l in open(os.path.join(R, "out", g, "map.txt")):
    p = l.split()
    if len(p) >= 2 and p[0].endswith(".bin"):
        base = int(p[1], 16); d = open(os.path.join(R, "out", g, p[0]), "rb").read()
        if base <= a < base + len(d) and (p[0] != "arm9.bin" or a < 0x02100000):
            md = capstone.Cs(capstone.CS_ARCH_ARM, capstone.CS_MODE_ARM if "--arm" in sys.argv else capstone.CS_MODE_THUMB)
            for i, ins in enumerate(md.disasm(d[a - base:a - base + n * 4], a)):
                if i >= n: break
                print(f"{ins.address:08X}  {ins.mnemonic} {ins.op_str}")
            break
