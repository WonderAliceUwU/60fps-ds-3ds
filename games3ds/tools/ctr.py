"""Minimal 3DS ROM helper (decrypted .3ds/.cci only, which is what Azahar uses).

    python games3ds/tools/ctr.py info  <rom.3ds>
    python games3ds/tools/ctr.py code  <rom.3ds> <out/code.bin>   # decompressed ExeFS .code
    python games3ds/tools/ctr.py ips   <code.bin> <patched.bin> <out.ips>   # diff -> IPS

code.bin is loaded at 0x00100000, so a virtual address A is file offset A - 0x100000.
Azahar applies `load/mods/<titleID>/exefs/code.ips` to the decompressed code.bin.
"""
from __future__ import annotations

import struct
import sys

MEDIA = 0x200
BASE = 0x100000


def _ncch(f):
    f.seek(0x100)
    magic = f.read(4)
    if magic == b"NCSD":
        f.seek(0x120)
        off = struct.unpack("<I", f.read(4))[0] * MEDIA
    elif magic == b"NCCH":
        off = 0
    else:
        raise SystemExit("not an NCSD/NCCH image")
    f.seek(off)
    hdr = f.read(0x200)
    if hdr[0x100:0x104] != b"NCCH":
        raise SystemExit("partition 0 is not NCCH")
    if not hdr[0x188 + 7] & 4:
        raise SystemExit("NCCH is encrypted (NoCrypto flag not set): decrypt it first")
    return off, hdr


def info(path):
    with open(path, "rb") as f:
        off, hdr = _ncch(f)
        tid = struct.unpack("<Q", hdr[0x108:0x110])[0]
        product = hdr[0x150:0x160].rstrip(b"\0").decode()
        f.seek(off + 0x200)
        ex = f.read(0x400)
    name = ex[:8].rstrip(b"\0").decode()
    flag = ex[0xD]
    remaster = struct.unpack("<H", ex[0xE:0x10])[0]
    text, rodata, data = (struct.unpack("<III", ex[o:o + 12]) for o in (0x10, 0x20, 0x30))
    bss = struct.unpack("<I", ex[0x3C:0x40])[0]
    print(f"title {tid:016X}  product {product}  name {name}  remaster {remaster}  "
          f"compressed {bool(flag & 1)}")
    for n, (a, pages, size) in zip(("text", "rodata", "data"), (text, rodata, data)):
        print(f"{n:6s} 0x{a:08X} size 0x{size:X}")
    print(f"bss    size 0x{bss:X}")


def _blz(buf: bytes) -> bytes:
    """Nintendo backwards LZ77 (ExeFS .code compression)."""
    top_bottom, extra = struct.unpack("<II", buf[-8:])
    enc_len = top_bottom & 0xFFFFFF
    hdr_len = top_bottom >> 24
    start = len(buf) - enc_len
    out = bytearray(buf) + bytearray(extra)
    src = len(buf) - hdr_len
    dst = len(out)
    while src > start:
        src -= 1
        flags = out[src]
        for bit in range(8):
            if src <= start:
                break
            if flags & (0x80 >> bit):
                src -= 2
                v = out[src] | out[src + 1] << 8
                disp = (v & 0xFFF) + 3
                n = (v >> 12) + 3
                for _ in range(n):
                    dst -= 1
                    out[dst] = out[dst + disp]
            else:
                src -= 1
                dst -= 1
                out[dst] = out[src]
            if dst <= start:
                break
    return bytes(out)


def code(path, dest):
    with open(path, "rb") as f:
        off, hdr = _ncch(f)
        f.seek(off + 0x200)
        compressed = f.read(0x400)[0xD] & 1
        exefs = off + struct.unpack("<I", hdr[0x1A0:0x1A4])[0] * MEDIA
        f.seek(exefs)
        eh = f.read(0x200)
        for i in range(10):
            name, o, size = struct.unpack("<8sII", eh[i * 16:i * 16 + 16])
            if name.rstrip(b"\0") == b".code":
                f.seek(exefs + 0x200 + o)
                buf = f.read(size)
                break
        else:
            raise SystemExit("no .code in ExeFS")
    if compressed:
        buf = _blz(buf)
    with open(dest, "wb") as g:
        g.write(buf)
    print(f"{dest}: 0x{len(buf):X} bytes")


def ips(orig, patched, dest):
    a = open(orig, "rb").read()
    b = open(patched, "rb").read()
    assert len(a) == len(b), "IPS diff expects same size"
    recs = []
    i = 0
    while i < len(a):
        if a[i] != b[i]:
            j = i
            while j < len(a) and a[j] != b[j] and j - i < 0xFFFF:
                j += 1
            recs.append((i, b[i:j]))
            i = j
        else:
            i += 1
    out = bytearray(b"PATCH")
    for o, d in recs:
        assert o < 1 << 24 and o != 0x454F46
        out += o.to_bytes(3, "big") + len(d).to_bytes(2, "big") + d
    out += b"EOF"
    open(dest, "wb").write(out)
    for o, d in recs:
        print(f"  0x{o + BASE:08X}: {d.hex()}")
    print(f"{dest}: {len(recs)} records")


if __name__ == "__main__":
    if len(sys.argv) < 3:
        raise SystemExit(__doc__)
    {"info": info, "code": code, "ips": ips}[sys.argv[1]](*sys.argv[2:])
