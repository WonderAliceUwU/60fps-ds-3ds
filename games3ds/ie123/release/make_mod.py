"""Build the Inazuma Eleven 1-2-3 60 fps Azahar mod from your own game dump.

    python make_mod.py "Inazuma Eleven 1-2-3.3ds" [output folder]

Needs Python 3 only. The .3ds must be a decrypted dump (the kind Azahar plays). Writes
<output folder>/00040000000BB800/ (exefs/code.ips + romfs/cro/*.cro): copy that folder into
Azahar's mods folder. The repo ships only patches (BPS against the original files); the patched
game files are made here, on your computer, from your copy.
"""
import os
import shutil
import struct
import sys
import zlib

HERE = os.path.dirname(os.path.abspath(__file__))
TITLE = "00040000000BB800"
MEDIA = 0x200
CROS = ["ina_main1.cro", "ina_main2.cro"]


def romfs_files(path):
    """-> (open file, {romfs path: (absolute offset, size)}) for a decrypted .3ds / .cci."""
    f = open(path, "rb")
    f.seek(0x100)
    magic = f.read(4)
    if magic == b"NCSD":
        f.seek(0x120)
        off = struct.unpack("<I", f.read(4))[0] * MEDIA
    elif magic == b"NCCH":
        off = 0
    else:
        raise SystemExit("not a .3ds/.cci dump")
    f.seek(off)
    hdr = f.read(0x200)
    if hdr[0x100:0x104] != b"NCCH" or not hdr[0x188 + 7] & 4:
        raise SystemExit("the dump is encrypted: use a decrypted dump (the one Azahar plays)")
    if struct.unpack("<Q", hdr[0x118:0x120])[0] != int(TITLE, 16):
        raise SystemExit("this is not Inazuma Eleven 1-2-3 (title %s)" % TITLE)
    romfs = off + struct.unpack("<I", hdr[0x1B0:0x1B4])[0] * MEDIA
    f.seek(romfs)
    iv = f.read(0x5C)
    master = struct.unpack("<I", iv[8:12])[0]
    bs = 1 << struct.unpack("<I", iv[0x4C:0x50])[0]
    l3 = romfs + ((0x60 + master + bs - 1) // bs) * bs
    f.seek(l3)
    h = struct.unpack("<10I", f.read(40))
    f.seek(l3 + h[3])
    dm = f.read(h[4])
    f.seek(l3 + h[7])
    fm = f.read(h[8])
    out = {}

    def walk(doff, prefix):
        _, _, child, fo, _, _ = struct.unpack("<6I", dm[doff:doff + 24])
        while fo != 0xFFFFFFFF:
            _, sib, data, size, _, nl = struct.unpack("<IIQQII", fm[fo:fo + 32])
            out[prefix + fm[fo + 32:fo + 32 + nl].decode("utf-16le")] = (l3 + h[9] + data, size)
            fo = sib
        while child != 0xFFFFFFFF:
            _, sib, _, _, _, nl = struct.unpack("<6I", dm[child:child + 24])
            walk(child, prefix + dm[child + 24:child + 24 + nl].decode("utf-16le") + "/")
            child = sib

    walk(0, "/")
    return f, out


def _num(d, i):
    data, shift = 0, 1
    while True:
        x = d[i]
        i += 1
        data += (x & 0x7F) * shift
        if x & 0x80:
            return data, i
        shift <<= 7
        data += shift


def bps_apply(src, patch):
    if patch[:4] != b"BPS1":
        raise SystemExit("bad patch file")
    i = 4
    ssize, i = _num(patch, i)
    tsize, i = _num(patch, i)
    msize, i = _num(patch, i)
    i += msize
    src_crc, tgt_crc = struct.unpack("<II", patch[-12:-4])
    if len(src) != ssize or zlib.crc32(src) & 0xFFFFFFFF != src_crc:
        raise SystemExit("your game file does not match the version this patch was made for")
    out = bytearray()
    srel = trel = 0
    while i < len(patch) - 12:
        v, i = _num(patch, i)
        cmd, ln = v & 3, (v >> 2) + 1
        if cmd == 0:
            out += src[len(out):len(out) + ln]
        elif cmd == 1:
            out += patch[i:i + ln]
            i += ln
        else:
            o, i = _num(patch, i)
            o = (-1 if o & 1 else 1) * (o >> 1)
            if cmd == 2:
                srel += o
                out += src[srel:srel + ln]
                srel += ln
            else:
                trel += o
                for _ in range(ln):
                    out.append(out[trel])
                    trel += 1
    if len(out) != tsize or zlib.crc32(out) & 0xFFFFFFFF != tgt_crc:
        raise SystemExit("patch result check failed")
    return bytes(out)


def main():
    if len(sys.argv) < 2:
        raise SystemExit(__doc__)
    dest = os.path.join(sys.argv[2] if len(sys.argv) > 2 else ".", TITLE)
    f, files = romfs_files(sys.argv[1])
    os.makedirs(os.path.join(dest, "exefs"), exist_ok=True)
    os.makedirs(os.path.join(dest, "romfs", "cro"), exist_ok=True)
    src = os.path.join(HERE, TITLE, "exefs", "code.ips")
    dst = os.path.join(dest, "exefs", "code.ips")
    if not (os.path.exists(dst) and os.path.samefile(src, dst)):   # run from release/: the folder is the mod
        shutil.copy(src, dst)
    for name in CROS:
        off, size = files["/cro/" + name]
        f.seek(off)
        patched = bps_apply(f.read(size), open(os.path.join(HERE, "patches", "cro", name + ".bps"), "rb").read())
        open(os.path.join(dest, "romfs", "cro", name), "wb").write(patched)
    print("done:", dest)


if __name__ == "__main__":
    main()
