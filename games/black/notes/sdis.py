"""Fast static disassembly from out/black/*.bin. python sdis.py <addr> <n> [t] [ovNNN]"""
import sys, capstone, os
a = int(sys.argv[1], 16); n = int(sys.argv[2]); thumb = "t" in sys.argv[3:]
ov = [x for x in sys.argv[3:] if x.startswith("ov")]
root = os.path.join(os.path.dirname(__file__), "../../../out/black")
m = {l.split()[0]: int(l.split()[1], 16) for l in open(os.path.join(root, "map.txt"))}
name = (ov[0] + ".bin") if ov else "arm9.bin"
d = open(os.path.join(root, name), "rb").read(); base = m[name]
md = capstone.Cs(capstone.CS_ARCH_ARM, capstone.CS_MODE_THUMB if thumb else capstone.CS_MODE_ARM)
sz = 2 if thumb else 4
pc = a; out = 0
while out < n:
    off = pc - base
    chunk = d[off:off + 4]
    ins = next(md.disasm(chunk, pc), None)
    if ins is None:
        print(f"{pc:08X}  {int.from_bytes(d[off:off+sz],'little'):0{sz*2}X}  .word"); pc += sz
    else:
        print(f"{pc:08X}  {int.from_bytes(ins.bytes,'little'):0{ins.size*2}X}  {ins.mnemonic} {ins.op_str}"); pc += ins.size
    out += 1
