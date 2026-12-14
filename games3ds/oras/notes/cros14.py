"""Loaded CROs and their runtime bases, from RO's linked list: the static CRS (magic 'CRO0' at
+0x80, found by page scan) links each loaded CRO (magic 'FIXD') through +0x88 next; +0x84 points to
the module name. Bench helper for hooks of CROs that load anywhere (patch60_14.ANYWHERE).

    from cros14 import loaded; loaded(emu) -> {"DllSequence.cro": 0x6F3000, ...}
    .venv/bin/python games3ds/oras/notes/cros14.py <state>
"""
import os
import struct
import sys


def loaded(emu):
    crs = next(p for p in range(0x00600000, 0x02000000, 0x1000)
               if emu.host(p) and emu.read_bytes(p + 0x80, 4) == b"CRO0")
    out, p = {}, struct.unpack("<I", emu.read_bytes(crs + 0x88, 4))[0]
    while p and len(out) < 64:
        name = emu.read_bytes(emu.read(p + 0x84), 48).split(b"\0")[0].decode()
        out[name + ".cro"] = p
        p = emu.read(p + 0x88)
    return out


if __name__ == "__main__":
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import emu14
    emu = emu14.new_emu14()
    emu.run(1)
    emu.load_state(sys.argv[1])
    for n, b in loaded(emu).items():
        print(f"{b:08X} {n}")
