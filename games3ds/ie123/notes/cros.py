"""List loaded CROs (mapped address, size, name) in a state.   cros.py <state>"""
import os, sys, struct
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ie import make_emu


def cros(emu, lo=0x00400000, hi=0x08000000):
    out = []
    for v in range(lo, hi, 0x1000):
        if not emu.host(v):
            continue
        h = emu.read_bytes(v + 0x80, 0x40)
        if h[:4] not in (b"CRO0", b"FIXD", b"FIXH"):
            continue
        name_off, nxt, prv, size = struct.unpack("<4I", h[4:20])
        code_off, code_size = struct.unpack("<2I", h[0x30:0x38])
        nm = emu.read_bytes(name_off, 32).split(b"\0")[0].decode(errors="replace") if emu.host(name_off) else "?"
        out.append((v, size, code_off, code_size, nm))
    return out


if __name__ == "__main__":
    emu = make_emu(sys.argv[1])
    for v, size, co, cs, nm in cros(emu):
        print(f"{v:#010x} size {size:#x} code {co:#x}+{cs:#x} {nm}")
