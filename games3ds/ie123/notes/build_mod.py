"""Build the IE 1-2-3 60 fps patch as an Azahar mod (local use: contains a patched game file).

Reads notes/patch60.py and writes:

  out/ie123/mod/00040000000BB800/exefs/code.ips          caves + code.bin hooks
  out/ie123/mod/00040000000BB800/romfs/cro/ina_main1.cro IE1 hooks (CRO file offset = address - 0xA89000)
  out/ie123/mod/00040000000BB800/romfs/cro/ina_main2.cro IE2 field + match hooks (ie2_field.py, ie2_match.py,
                                                          offset = address - 0x9EC000)

Copy the 00040000000BB800 folder to `Azahar/load/mods/` (`--install <Azahar user dir>` does it
locally; `--push` copies it to the Retroid over adb). No cheat is needed: the gate in code.bin keeps
every scene that is not rescaled at the original 30 fps by itself.

The `bl` from ina_main1 to a cave in code.bin is PC-relative, so the mod relies on ina_main1 being
mapped at 0x00A89000 (the game picks that address; same in Old and New 3DS states).

    .venv/bin/python games3ds/ie123/notes/build_mod.py [--install <dir>] [--push]
"""
import os
import shutil
import struct
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(ROOT, "games3ds", "tools"))
import patch60 as P  # noqa: E402

TID = "00040000000BB800"
ROM = os.path.join(ROOT, "roms", "Inazuma Eleven 1-2-3.3ds")
OUT = os.path.join(ROOT, "out", "ie123", "mod")
# The player's Spanish translation layer (translation.py): when present, its CROs are the base.
TRANSLATION = os.path.join(ROOT, "out", "ie123", "translation", "romfs")
CODE_BASE = 0x00100000
CROS = {"ina_main1.cro": P.M1}   # file -> (mapped lo, hi)
import ie2_field as IE2  # noqa: E402  (IE2 field, ina_main2.cro maps at 0x9EC000, overlapping IE1)
CRO2 = {"ina_main2.cro": IE2.M2}   # its words come only from IE2.cro_patches()
RETROID_MODS = "/sdcard/Azahar/load/mods"
ADB = shutil.which("adb") or os.path.expanduser("~/Library/Android/sdk/platform-tools/adb")


def romfs_files(rom):
    """-> {path: (absolute offset, size)} for every romfs file (decrypted .3ds)."""
    import ctr
    f = open(rom, "rb")
    off, hdr = ctr._ncch(f)
    romfs = off + struct.unpack("<I", hdr[0x1B0:0x1B4])[0] * ctr.MEDIA
    f.seek(romfs)
    iv = f.read(0x5C)
    assert iv[:4] == b"IVFC"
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

    def walk(doff, path):
        _, _, child, fo, _, _ = struct.unpack("<6I", dm[doff:doff + 24])
        while fo != 0xFFFFFFFF:
            _, sib, data, size, _, nl = struct.unpack("<IIQQII", fm[fo:fo + 32])
            out[path + fm[fo + 32:fo + 32 + nl].decode("utf-16le")] = (l3 + h[9] + data, size)
            fo = sib
        while child != 0xFFFFFFFF:
            _, sib, _, _, _, nl = struct.unpack("<6I", dm[child:child + 24])
            walk(child, path + dm[child + 24:child + 24 + nl].decode("utf-16le") + "/")
            child = sib
    walk(0, "/")
    return out, f


def put(buf, off, orig, new, what):
    have = struct.unpack_from("<I", buf, off)[0]
    if have != orig:
        raise SystemExit(f"{what}: expected {orig:08X} at file offset 0x{off:X}, found {have:08X}")
    struct.pack_into("<I", buf, off, new)


def build():
    import contextlib
    import io
    import ctr
    files, f = romfs_files(ROM)
    cros = {}
    for name in {**CROS, **CRO2}:
        tr = os.path.join(TRANSLATION, "cro", name)
        if os.path.exists(tr):
            cros[name] = bytearray(open(tr, "rb").read())
            continue
        o, size = files["/cro/" + name]
        f.seek(o)
        cros[name] = bytearray(f.read(size))
    code_path = os.path.join(ROOT, "out", "ie123", "code.bin")
    if not os.path.exists(code_path):
        ctr.code(ROM, code_path)
    code = bytearray(open(code_path, "rb").read())
    report = []
    for a, (orig, new) in sorted(P.patches().items()):
        for name, (lo, hi) in CROS.items():
            if lo <= a < hi:
                put(cros[name], a - lo, orig, new, f"{a:08X}")
                report.append(f"{name} {a:08X} {orig:08X} -> {new:08X}")
                break
        else:
            put(code, a - CODE_BASE, orig, new, f"{a:08X}")
            report.append(f"code.bin {a:08X} {orig:08X} -> {new:08X}")
    import ie2_match
    cro2 = dict(IE2.cro_patches())
    cro2.update(ie2_match.patches())        # IE2 matches (IE_IE2MATCH=0 leaves them out)
    for a, (orig, new) in sorted(cro2.items()):
        put(cros["ina_main2.cro"], a - IE2.M2[0], orig, new, f"{a:08X}")
        report.append(f"ina_main2.cro {a:08X} {orig:08X} -> {new:08X}")
    mod = os.path.join(OUT, TID)
    shutil.rmtree(mod, ignore_errors=True)
    os.makedirs(os.path.join(mod, "exefs"))
    os.makedirs(os.path.join(mod, "romfs", "cro"))
    patched = os.path.join(OUT, "code.patched.bin")
    open(patched, "wb").write(code)
    with contextlib.redirect_stdout(io.StringIO()):
        ctr.ips(code_path, patched, os.path.join(mod, "exefs", "code.ips"))
    os.remove(patched)
    for name, buf in cros.items():
        open(os.path.join(mod, "romfs", "cro", name), "wb").write(buf)
    return report


def install(user_dir):
    dst = os.path.join(user_dir, "load", "mods", TID)
    shutil.rmtree(dst, ignore_errors=True)
    shutil.copytree(os.path.join(OUT, TID), dst)
    for d, _, names in os.walk(TRANSLATION):          # translation layer, linked (archive.fa is 1.6 GB)
        for n in names:
            t = os.path.join(dst, "romfs", os.path.relpath(os.path.join(d, n), TRANSLATION))
            if not os.path.exists(t):
                os.makedirs(os.path.dirname(t), exist_ok=True)
                os.symlink(os.path.join(d, n), t)
    return dst


def push():
    src = os.path.join(OUT, TID)
    # only our files: the translation layer (translation.py --push) lives in the same romfs folder
    dst = f"{RETROID_MODS}/{TID}"
    subprocess.run([ADB, "shell", "rm", "-rf", f"{dst}/exefs"], check=True)
    for d, _, names in os.walk(src):
        rel = os.path.relpath(d, src)
        subprocess.run([ADB, "shell", "mkdir", "-p", f"{dst}/{rel}"], check=True)
        for n in names:
            subprocess.run([ADB, "push", os.path.join(d, n), f"{dst}/{rel}/{n}"], check=True, capture_output=True)
    return f"{RETROID_MODS}/{TID}"


if __name__ == "__main__":
    report = build()
    print("\n".join(report))
    print(f"code.ips {os.path.getsize(os.path.join(OUT, TID, 'exefs', 'code.ips'))} bytes")
    if "--install" in sys.argv:
        print("installed to", install(sys.argv[sys.argv.index("--install") + 1]))
    if "--push" in sys.argv:
        print("pushed to", push())
