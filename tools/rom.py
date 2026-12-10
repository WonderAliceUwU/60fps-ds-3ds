"""Static ROM inspection (no emulator).

    python tools/rom.py info    games/<game>                  # header and overlay table
    python tools/rom.py extract games/<game>                  # decompressed arm9 + overlays -> out/<game>/
    python tools/rom.py find    games/<game> 00001800 [--16]   # find a value in code and data

`find` returns RAM addresses (arm9 at its base, overlays at their load address), useful to
locate physics constants, literal pools, etc. Several overlays may share the same RAM
address; the output says which one.
"""
from __future__ import annotations

import os
import struct
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def load(gdir):
    import ndspy.rom
    from codes import load_game
    from retroid import ensure_rom
    g = load_game(gdir)
    return g, ndspy.rom.NintendoDSRom.fromFile(ensure_rom(os.path.join(ROOT, g["rom"])))


def blobs(rom):
    """[(name, ram_address, bytes)] of the decompressed ARM9 code."""
    try:
        arm9 = rom.loadArm9().save(compress=False)
    except struct.error:
        # Some ROMs (e.g. Pokemon Black) have a copy table ndspy can't parse: use the raw
        # decompressed file. Addresses are right up to the autoload sections (ITCM/DTCM).
        import ndspy.codeCompression
        arm9 = ndspy.codeCompression.decompress(rom.arm9)
    out = [("arm9", rom.arm9RamAddress, arm9)]
    for oid, ov in sorted(rom.loadArm9Overlays().items()):
        out.append((f"ov{oid:03d}", ov.ramAddress, ov.data))
    return out


def main():
    a = sys.argv[1:]
    if len(a) < 2:
        raise SystemExit(__doc__)
    cmd, gdir = a[0], a[1]
    g, rom = load(gdir)
    if cmd == "info":
        print(f"{rom.name.decode(errors='replace')}  code {rom.idCode.decode()}  "
              f"arm9 at {rom.arm9RamAddress:08X}, entry {rom.arm9EntryAddress:08X}")
        for name, ram, data in blobs(rom):
            print(f"{name}  RAM {ram:08X}-{ram + len(data):08X}  ({len(data)} bytes)")
    elif cmd == "extract":
        d = os.path.join(ROOT, "out", os.path.basename(os.path.abspath(gdir)))
        os.makedirs(d, exist_ok=True)
        with open(os.path.join(d, "map.txt"), "w") as m:
            for name, ram, data in blobs(rom):
                open(os.path.join(d, f"{name}.bin"), "wb").write(data)
                m.write(f"{name}.bin {ram:08X} {len(data)}\n")
        print(f"Extracted to {os.path.relpath(d, ROOT)}/ (map.txt gives each file's load address)")
    elif cmd == "find":
        val = int(a[2], 16)
        size = 2 if "--16" in a else 4
        pat = struct.pack("<H" if size == 2 else "<I", val)
        hits = 0
        for name, ram, data in blobs(rom):
            i = data.find(pat)
            while i != -1:
                if i % size == 0:
                    print(f"{ram + i:08X}  {name}+{i:X}")
                    hits += 1
                    if hits >= 200:
                        print("... more than 200 hits, narrow the search")
                        return
                i = data.find(pat, i + 1)
        print(f"{hits} hits")
    else:
        raise SystemExit(__doc__)


if __name__ == "__main__":
    main()
