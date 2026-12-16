"""Port the community 60 fps render patch (USA Rev 1, AlonBorodAHub/mario-3d-land-60fps,
patch/code.ips v0.2-preview) to EUR v1.0 (0004000000053F00).

EUR v1.0 text = USA Rev 1 text shifted: +4 from 0x11ABF8 (EUR has a padding word before that
function), +8 from at least 0x129064 to the end of text. rodata/data/bss are at the same addresses
(same globals 0x3E23E8, vtables 0x3D81BC/0x3D9628 point to USA+8 code). So every record moves +8
except the 0x11ABF8 hook, and branches into the +4 region are re-encoded.

    port_ref.py <reference code.ips> <out dir>   # writes <out>/exefs/code.ips and <out>/exheader.bin
"""
import os, struct, sys
sys.path.insert(0, os.path.dirname(__file__))
import sm

TEXT_END_USA = 0x3A177C


def usa2eur(a):
    if a >= 0x3A2000:
        return a
    if 0x11ABF8 <= a < 0x129000:
        return a + 4
    if 0x129000 <= a < TEXT_END_USA + 0x1000:
        return a + 8
    raise ValueError(f"no mapping for USA {a:#x}")


def read_ips(path):
    d = open(path, "rb").read()
    assert d[:5] == b"PATCH"
    i, recs = 5, []
    while d[i:i + 3] != b"EOF":
        off = int.from_bytes(d[i:i + 3], "big"); n = int.from_bytes(d[i + 3:i + 5], "big"); i += 5
        assert n
        recs.append((off + 0x100000, d[i:i + n])); i += n
    return recs


def branch_target(addr, w):
    if (w >> 25) & 7 != 5 or (w >> 28) == 0xF:
        return None
    off = w & 0xFFFFFF
    if off & 0x800000:
        off -= 0x1000000
    return addr + 8 + 4 * off


def encode_branch(addr, w, target):
    off = (target - addr - 8) // 4
    return (w & 0xFF000000) | (off & 0xFFFFFF)


def port(recs):
    words = {}
    code = open(sm.CODE, "rb").read()
    for a, b in recs:
        ea = usa2eur(a)
        for k in range(0, len(b), 4):
            w = struct.unpack_from("<I", b, k)[0]
            ua, na = a + k, ea + k
            t = branch_target(ua, w) if a < TEXT_END_USA + 0x1000 else None
            if t is not None and 0x100000 <= t < 0x3A2000:
                w = encode_branch(na, w, usa2eur(t))
            words[na] = w
    # sanity: the displaced instructions the cave replays must match EUR code at the hook sites
    return words


def exheader(dest):
    rom = sm.ROM
    with open(rom, "rb") as f:
        f.seek(0x120)
        off = struct.unpack("<I", f.read(4))[0] * 0x200
        f.seek(off + 0x200)
        ex = bytearray(f.read(0x800))
    bss = struct.unpack_from("<I", ex, 0x3C)[0]
    assert bss == 0x3D684, hex(bss)
    struct.pack_into("<I", ex, 0x3C, 0x7E684)     # bss end 0x432000 -> 0x473000 (cave work area)
    open(dest, "wb").write(ex)


if __name__ == "__main__":
    src, out = sys.argv[1], sys.argv[2]
    words = port(read_ips(src))
    sm.write_ips(words, os.path.join(out, "exefs", "code.ips"))
    exheader(os.path.join(out, "exheader.bin"))
    print(len(words), "words ->", out)
