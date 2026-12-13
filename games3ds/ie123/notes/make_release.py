"""Refresh the public IE 1-2-3 release (games3ds/ie123/release/) from the current mod build.

The mod built by build_mod.py contains patched game files (the CROs), which are not published.
This writes only:
  release/00040000000BB800/exefs/code.ips      (our own code: hooks and caves)
  release/patches/cro/<name>.cro.bps           (BPS diffs against the original CROs)
and checks every BPS with release/make_mod.py's own applier.

    .venv/bin/python games3ds/ie123/notes/make_release.py
"""
import os
import shutil
import struct
import subprocess
import sys
import zlib

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
REL = os.path.join(ROOT, "games3ds", "ie123", "release")
sys.path.insert(0, HERE)
sys.path.insert(0, REL)
import build_mod as B  # noqa: E402
import make_mod as M  # noqa: E402


def _num(n):
    out = bytearray()
    while True:
        x = n & 0x7F
        n >>= 7
        if n == 0:
            out.append(0x80 | x)
            return bytes(out)
        out.append(x)
        n -= 1


def bps_create(src, tgt):
    """Minimal BPS: SourceRead where the target equals the source at the same offset, else TargetRead."""
    p = bytearray(b"BPS1") + _num(len(src)) + _num(len(tgt)) + _num(0)
    i, n = 0, len(tgt)
    while i < n:
        same = i < len(src) and src[i] == tgt[i]
        j = i
        while j < n and (j < len(src) and src[j] == tgt[j]) == same:
            j += 1
        ln = j - i
        p += _num(((ln - 1) << 2) | (0 if same else 1))
        if not same:
            p += tgt[i:j]
        i = j
    p += struct.pack("<II", zlib.crc32(src) & 0xFFFFFFFF, zlib.crc32(tgt) & 0xFFFFFFFF)
    p += struct.pack("<I", zlib.crc32(bytes(p)) & 0xFFFFFFFF)
    return bytes(p)


def main():
    subprocess.run([sys.executable, os.path.join(HERE, "build_mod.py")], check=True, capture_output=True)
    mod = os.path.join(B.OUT, B.TID)
    dst = os.path.join(REL, B.TID, "exefs")
    os.makedirs(dst, exist_ok=True)
    shutil.copy(os.path.join(mod, "exefs", "code.ips"), os.path.join(dst, "code.ips"))
    files, f = B.romfs_files(B.ROM)
    for name in sorted(os.listdir(os.path.join(mod, "romfs", "cro"))):
        off, size = files["/cro/" + name]
        f.seek(off)
        src = f.read(size)
        tgt = open(os.path.join(mod, "romfs", "cro", name), "rb").read()
        patch = bps_create(src, tgt)
        if M.bps_apply(src, patch) != tgt:
            raise SystemExit(f"{name}: BPS check failed")
        out = os.path.join(REL, "patches", "cro", name + ".bps")
        os.makedirs(os.path.dirname(out), exist_ok=True)
        open(out, "wb").write(patch)
        print(f"{name}.bps {len(patch)} bytes (checked)")
    print("code.ips", os.path.getsize(os.path.join(dst, "code.ips")), "bytes")


if __name__ == "__main__":
    main()
