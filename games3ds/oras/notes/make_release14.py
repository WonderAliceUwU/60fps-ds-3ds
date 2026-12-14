"""Write the public Omega Ruby v1.4 release (games3ds/oras/release14/) from the current v1.4 mod build.

The mod built by `build_mod.py --v14` contains patched game files (CROs), which are not published.
Azahar applies `romfs_ext/<file>.bps` to files at the RomFS root (all ORAS CROs are there), so the
release is the mod folder with BPS patches instead of CROs, ready to copy, plus the cheat:
  release14/000400000011C400/exefs/code.ips              (our own code: hooks and caves)
  release14/000400000011C400/romfs_ext/<name>.cro.bps    (BPS against the v1.4 CROs)
  release14/000400000011C400.txt                         (cheats file: the enabler)
Every BPS is checked by applying it to the source CRO (out/oras14/cro/, see port14.py --extract).

    .venv/bin/python games3ds/oras/notes/make_release14.py
"""
import os
import shutil
import subprocess
import sys
import zlib

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
sys.path.insert(0, os.path.join(ROOT, "games3ds", "ie123", "notes"))
sys.path.insert(0, os.path.join(ROOT, "games3ds", "ie123", "release"))
from make_release import bps_create  # noqa: E402
from make_mod import bps_apply  # noqa: E402

TID = "000400000011C400"
MOD = os.path.join(ROOT, "out", "oras14", "mod")
CRO14 = os.path.join(ROOT, "out", "oras14", "cro")
REL = os.path.join(ROOT, "games3ds", "oras", "release14")
TITLE = "[60 fps (needs the 60 fps mod in load/mods), v1.4, hold R for 30]"


def main():
    subprocess.run([sys.executable, os.path.join(HERE, "build_mod.py"), "--v14"],
                   check=True, capture_output=True)
    dst = os.path.join(REL, TID)
    shutil.rmtree(dst, ignore_errors=True)
    os.makedirs(os.path.join(dst, "exefs"))
    os.makedirs(os.path.join(dst, "romfs_ext"))
    shutil.copy(os.path.join(MOD, TID, "exefs", "code.ips"), os.path.join(dst, "exefs", "code.ips"))
    romfs = os.path.join(MOD, TID, "romfs")
    for name in sorted(os.listdir(romfs)):
        src = open(os.path.join(CRO14, name), "rb").read()
        tgt = open(os.path.join(romfs, name), "rb").read()
        patch = bps_create(src, tgt)
        if bps_apply(src, patch) != tgt:
            raise SystemExit(f"{name}: BPS check failed")
        open(os.path.join(dst, "romfs_ext", name + ".bps"), "wb").write(patch)
        print(f"{name}.bps {len(patch)} bytes (checked, source crc32 {zlib.crc32(src):08x})")
    enabler = open(os.path.join(MOD, "enabler.txt")).read().splitlines()
    cheat = [TITLE, "*citra_enabled"] + enabler[1:]
    open(os.path.join(REL, TID + ".txt"), "w").write("\n".join(cheat) + "\n")
    print("code.ips", os.path.getsize(os.path.join(dst, "exefs", "code.ips")), "bytes")


if __name__ == "__main__":
    main()
