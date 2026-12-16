"""Bake LayeredFS-style replacement files into a decrypted .3ds (CCI): one standalone ROM.

    .venv/bin/python games3ds/tools/romfs_replace.py <in.3ds> <romfs dir> <out.3ds> [--check]

Every file under <romfs dir> (path relative to it = path in the RomFS, e.g. cro/a.cro) replaces the
file of the same path in partition 0's RomFS; new paths are refused. The RomFS level 3 is laid out
again in the original file order (data 16-byte aligned), the IVFC hash tree (level 2, level 1,
master hash) is recomputed, and the NCCH (RomFS size, superblock hash, content size) and NCSD
(partition table, image size) headers are updated. Later partitions (manual, update data) are copied
after it. The NCCH RSA signature is not redone (emulators don't check it on a decrypted dump).

--check re-reads <out.3ds> and verifies the whole hash tree and each replaced file.
"""
import hashlib
import os
import struct
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ctr  # noqa: E402

MU = ctr.MEDIA
CHUNK = 1 << 22


def align(x, a):
    return (x + a - 1) // a * a


def parse(f, off, hdr):
    """-> romfs base, IVFC fields, level3 base, level3 header words, file list"""
    romfs = off + struct.unpack("<I", hdr[0x1B0:0x1B4])[0] * MU
    f.seek(romfs)
    iv = f.read(0x60)
    assert iv[:4] == b"IVFC", "no IVFC header"
    master = struct.unpack("<I", iv[8:12])[0]
    lv = [struct.unpack("<QQI", iv[0x0C + 0x18 * i:0x0C + 0x18 * i + 20]) for i in range(3)]
    bs = 1 << lv[2][2]
    l3 = romfs + align(0x60 + master, bs)
    f.seek(l3)
    h = list(struct.unpack("<10I", f.read(40)))
    f.seek(l3 + h[3])
    dm = f.read(h[4])
    f.seek(l3 + h[7])
    fm = bytearray(f.read(h[8]))
    files = []   # (meta offset, path, data offset, size)

    def walk(doff, path):
        _, _, child, fo, _, _ = struct.unpack("<6I", dm[doff:doff + 24])
        while fo != 0xFFFFFFFF:
            _, sib, data, size, _, nl = struct.unpack("<IIQQII", fm[fo:fo + 32])
            files.append((fo, path + fm[fo + 32:fo + 32 + nl].decode("utf-16le"), data, size))
            fo = sib
        while child != 0xFFFFFFFF:
            _, sib, _, _, _, nl = struct.unpack("<6I", dm[child:child + 24])
            walk(child, path + dm[child + 24:child + 24 + nl].decode("utf-16le") + "/")
            child = sib
    walk(0, "")
    return romfs, master, lv, bs, l3, h, fm, files


def hash_blocks(data, bs):
    out = bytearray()
    for i in range(0, len(data), bs):
        out += hashlib.sha256(data[i:i + bs].ljust(bs, b"\0")).digest()
    return bytes(out)


class Hasher:
    """Writes a stream and keeps the SHA-256 of each bs block (zero-padded tail)."""

    def __init__(self, g, bs):
        self.g, self.bs, self.buf, self.hashes, self.n = g, bs, bytearray(), bytearray(), 0

    def write(self, b):
        self.g.write(b)
        self.n += len(b)
        self.buf += b
        bs = self.bs
        full = len(self.buf) // bs * bs
        if full:
            mv = memoryview(self.buf)
            for i in range(0, full, bs):
                self.hashes += hashlib.sha256(mv[i:i + bs]).digest()
            mv.release()
            del self.buf[:full]

    def finish(self):
        if self.buf:
            self.hashes += hashlib.sha256(bytes(self.buf).ljust(self.bs, b"\0")).digest()
            self.buf = bytearray()
        return bytes(self.hashes)


def copy(f, g, start, n):
    f.seek(start)
    while n:
        b = f.read(min(CHUNK, n))
        g.write(b)
        n -= len(b)


def build(src, repl_dir, dst):
    repl = {}
    for root, _, names in os.walk(repl_dir):
        for nm in names:
            if nm.startswith("."):
                continue
            p = os.path.join(root, nm)
            repl[os.path.relpath(p, repl_dir).replace(os.sep, "/")] = p
    f = open(src, "rb")
    ncsd = bytearray(f.read(0x200))
    assert ncsd[0x100:0x104] == b"NCSD", "not a CCI"
    parts = [struct.unpack_from("<II", ncsd, 0x120 + 8 * i) for i in range(8)]
    off, hdr = ctr._ncch(f)
    hdr = bytearray(hdr)
    romfs, master, lv, bs, l3, h, fm, files = parse(f, off, hdr)
    paths = {p for _, p, _, _ in files}
    bad = sorted(set(repl) - paths)
    if bad:
        raise SystemExit(f"not in the RomFS (new files are not supported): {bad}")
    # new level 3 layout: same file order by data offset, 16-byte aligned
    order = sorted(files, key=lambda t: t[2])
    pos, plan = 0, []
    for fo, p, data, size in order:
        pos = align(pos, 16)
        nsize = os.path.getsize(repl[p]) if p in repl else size
        struct.pack_into("<QQ", fm, fo + 8, pos, nsize)
        plan.append((p, data, size, pos, nsize))
        pos += nsize
    l3size = h[9] + pos
    g = open(dst, "w+b")
    # everything before the RomFS: NCSD header, gap, NCCH up to RomFS (patched headers later)
    copy(f, g, 0, romfs)
    l3_phys = romfs + align(0x60 + master, bs)
    g.write(b"\0" * (l3_phys - g.tell()))
    hs = Hasher(g, bs)
    f.seek(l3)
    meta = bytearray(f.read(h[9]))
    meta[h[7]:h[7] + h[8]] = fm
    hs.write(bytes(meta))
    done = 0
    for p, data, size, npos, nsize in plan:
        hs.write(b"\0" * (h[9] + npos - hs.n))
        if p in repl:
            with open(repl[p], "rb") as r:
                while True:
                    b = r.read(CHUNK)
                    if not b:
                        break
                    hs.write(b)
            done += 1
        else:
            f.seek(l3 + h[9] + data)
            n = size
            while n:
                b = f.read(min(CHUNK, n))
                hs.write(b)
                n -= len(b)
    assert hs.n == l3size
    l2data = hs.finish()
    g.write(b"\0" * (align(g.tell() - l3_phys, bs) - (g.tell() - l3_phys)))
    l1data = hash_blocks(l2data, bs)
    mdata = hash_blocks(l1data, bs)
    # physical order after level 3 as in the original: level 1 then level 2, each block aligned
    l1_phys = g.tell()
    g.write(l1data + b"\0" * (align(len(l1data), bs) - len(l1data)))
    g.write(l2data + b"\0" * (align(len(l2data), bs) - len(l2data)))
    romfs_end = align(g.tell(), MU)
    g.write(b"\0" * (romfs_end - g.tell()))
    # IVFC header: logical offsets level1 0, level2, level3 (each block aligned)
    l1o, l2o = 0, align(len(l1data), bs)
    l3o = l2o + align(len(l2data), bs)
    iv = bytearray(0x60)
    iv[:4] = b"IVFC"
    struct.pack_into("<II", iv, 4, 0x10000, len(mdata))
    for i, (lo, sz) in enumerate(((l1o, len(l1data)), (l2o, len(l2data)), (l3o, l3size))):
        struct.pack_into("<QQI", iv, 0x0C + 0x18 * i, lo, sz, lv[i][2])
    struct.pack_into("<I", iv, 0x54, 0x5C)
    g.seek(romfs)
    g.write(bytes(iv) + mdata)
    assert l1_phys >= romfs  # sanity
    # NCCH header
    rsize = (romfs_end - romfs) // MU
    struct.pack_into("<I", hdr, 0x1B4, rsize)
    hreg = struct.unpack_from("<I", hdr, 0x1B8)[0] * MU
    g.seek(romfs)
    struct.pack_into("<32s", hdr, 0x1E0, hashlib.sha256(g.read(hreg)).digest())
    content = (romfs_end - off) // MU
    struct.pack_into("<I", hdr, 0x104, content)
    g.seek(off)
    g.write(bytes(hdr))
    # later partitions, then NCSD table and image size
    struct.pack_into("<II", ncsd, 0x120, parts[0][0], content)
    end = romfs_end
    for i in range(1, 8):
        po, ps = parts[i]
        if not ps:
            continue
        g.seek(end)
        copy(f, g, po * MU, ps * MU)
        struct.pack_into("<II", ncsd, 0x120 + 8 * i, end // MU, ps)
        end += ps * MU
    if end // MU > struct.unpack_from("<I", ncsd, 0x104)[0]:   # card size: keep it unless outgrown
        struct.pack_into("<I", ncsd, 0x104, end // MU)
    g.seek(0)
    g.write(bytes(ncsd))
    g.truncate(end)
    g.close()
    print(f"{dst}: {done} files replaced, RomFS level 3 0x{l3size:X} bytes, image {end / 2**30:.2f} GiB")


def check(path, repl_dir=None):
    f = open(path, "rb")
    off, hdr = ctr._ncch(f)
    romfs, master, lv, bs, l3, h, fm, files = parse(f, off, hdr)
    hreg = struct.unpack("<I", hdr[0x1B8:0x1BC])[0] * MU
    f.seek(romfs)
    assert hashlib.sha256(f.read(hreg)).digest() == hdr[0x1E0:0x200], "superblock hash"
    f.seek(romfs + 0x60)
    mdata = f.read(master)
    l3_phys = l3
    l1_phys = l3_phys + align(lv[2][1], bs)
    l2_phys = l1_phys + align(lv[0][1], bs)
    f.seek(l1_phys)
    l1 = f.read(lv[0][1])
    f.seek(l2_phys)
    l2 = f.read(lv[1][1])
    assert hash_blocks(l1, bs) == mdata, "master hash"
    assert hash_blocks(l2, bs) == l1, "level 1"
    f.seek(l3_phys)
    n, i, l3h = lv[2][1], 0, bytearray()
    while n:
        b = f.read(min(bs, n))
        l3h += hashlib.sha256(b.ljust(bs, b"\0")).digest()
        n -= len(b)
        i += 1
    assert bytes(l3h) == l2, "level 2"
    print(f"{path}: IVFC tree OK ({i} blocks)")
    if repl_dir:
        byp = {p: (d, s) for _, p, d, s in files}
        for root, _, names in os.walk(repl_dir):
            for nm in names:
                if nm.startswith("."):
                    continue
                q = os.path.join(root, nm)
                p = os.path.relpath(q, repl_dir).replace(os.sep, "/")
                d, s = byp[p]
                assert s == os.path.getsize(q), p
                f.seek(l3 + h[9] + d)
                a, b = hashlib.md5(), hashlib.md5()
                n = s
                while n:
                    c = f.read(min(CHUNK, n))
                    a.update(c)
                    n -= len(c)
                with open(q, "rb") as r:
                    for c in iter(lambda: r.read(CHUNK), b""):
                        b.update(c)
                assert a.digest() == b.digest(), p
                print(f"  {p}: same as the replacement")


if __name__ == "__main__":
    if len(sys.argv) < 4:
        raise SystemExit(__doc__)
    build(sys.argv[1], sys.argv[2], sys.argv[3])
    if "--check" in sys.argv:
        check(sys.argv[3], sys.argv[2])
