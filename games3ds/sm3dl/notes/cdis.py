"""Disassemble code.bin (loaded at 0x100000): cdis.py <addr> <count>"""
import os, sys
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM
ROOT = os.path.abspath(__file__ + "/../../../..")
CODE = open(os.path.join(ROOT, "out", "sm3dl", "code.bin"), "rb").read()
BASE = 0x100000
md = Cs(CS_ARCH_ARM, CS_MODE_ARM)
md.skipdata = True
def word(a):
    return int.from_bytes(CODE[a - BASE:a - BASE + 4], "little")
def dis(a, n):
    out = []
    for i in md.disasm(CODE[a - BASE:a - BASE + 4 * n], a):
        extra = ""
        if i.mnemonic.startswith("ldr") and "[pc, #" in i.op_str:
            lit = i.address + 8 + int(i.op_str.split("#")[-1].rstrip("]"), 0)
            extra = f"  ; ={word(lit):#x}"
        out.append(f"{i.address:08x}: {i.mnemonic:8s} {i.op_str}{extra}")
    return out
if __name__ == "__main__":
    print("\n".join(dis(int(sys.argv[1], 16), int(sys.argv[2]))))
