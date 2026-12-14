"""Disassemble code.bin (loaded at 0x100000):  cdis.py <addr> <count>"""
import os, sys
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
CODE = open(os.path.join(ROOT, "out", "ie123", "code.bin"), "rb").read()
BASE = 0x100000
# ina_main1.cro as loaded in out/ie123/auto/00300.st (relocated), dumped to out/ie123/ina_main1.mem
_M1 = os.path.join(ROOT, "out", "ie123", "ina_main1.mem")
M1, M1BASE = (open(_M1, "rb").read() if os.path.exists(_M1) else b""), 0xA89000
if os.environ.get("CRO") == "2":   # IE2: ina_main2 as loaded (dumped from out/ie123/ie2_ko.st) at 0x9EC000
    _M1 = os.path.join(ROOT, "out", "ie123", "ina_main2.mem")
    M1, M1BASE = open(_M1, "rb").read(), 0x9EC000
if os.environ.get("CRO") == "menu":   # hexagon game selector: ina_menu as loaded (dumped from states/ie2_menu.st) at 0xCA1000
    _M1 = os.path.join(ROOT, "out", "ie123", "ina_menu.mem")
    M1, M1BASE = open(_M1, "rb").read(), 0xCA1000


def _src(a):
    return (M1, M1BASE) if M1BASE <= a < M1BASE + len(M1) else (CODE, BASE)
md = Cs(CS_ARCH_ARM, CS_MODE_ARM)
md.skipdata = True

def word(a):
    buf, base = _src(a)
    return int.from_bytes(buf[a - base:a - base + 4], "little")

def dis(a, n):
    out = []
    buf, base = _src(a)
    for i in md.disasm(buf[a - base:a - base + 4 * n], a):
        extra = ""
        if i.mnemonic.startswith(("ldr", "vldr")) and "[pc" in i.op_str:
            try:
                off = int(i.op_str.split("#")[-1].rstrip("]"), 0) if "#" in i.op_str else 0
                t = i.address + 8 + off
                extra = f"  ; ={word(t):#x}"
            except ValueError:
                pass
        out.append(f"{i.address:08x}: {i.mnemonic:8s} {i.op_str}{extra}")
    return out

if __name__ == "__main__":
    print("\n".join(dis(int(sys.argv[1], 0), int(sys.argv[2]))))
