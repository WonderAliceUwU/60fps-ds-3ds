"""Find objects whose first word is in [vlo, vhi): findobj.py <state> <vlo> <vhi> [off value]"""
import os, sys, struct
sys.path.insert(0, os.path.dirname(__file__))
import sm
emu = sm.make_emu(os.path.join(sm.STATES, sys.argv[1] + ".st"))
vlo, vhi = int(sys.argv[2], 16), int(sys.argv[3], 16)
chk = (int(sys.argv[4], 16), int(sys.argv[5], 0)) if len(sys.argv) > 5 else None
for base in (0x08000000, 0x14000000, 0x30000000, 0x00400000):
    for p in range(base, base + 0x4000000, 0x1000):
        try:
            b = emu.read_bytes(p, 0x1000)
        except Exception:
            continue
        w = struct.unpack("<1024I", b)
        for j, x in enumerate(w):
            if vlo <= x < vhi:
                a = p + 4 * j
                if chk:
                    try:
                        if emu.read(a + chk[0]) != chk[1]:
                            continue
                    except Exception:
                        continue
                print(hex(a), hex(x))
