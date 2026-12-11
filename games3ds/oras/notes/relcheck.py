"""Check the public release (games3ds/oras/release: code.ips + cheat, no CRO files): boot with only
exefs/code.ips installed in a bench save dir, run the release cheat every VBlank (a small Gateway
interpreter for the code types it uses), and check the field gets every hook and 60 Hz.

    .venv/bin/python games3ds/oras/notes/relcheck.py <save dir with Azahar/load/mods> [frames]
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(ROOT, "games3ds", "tools"))
from emu3ds import Emu3DS  # noqa: E402
import patch60 as P  # noqa: E402

CHEAT = os.path.join(ROOT, "games3ds", "oras", "release", "000400000011C400.txt")


def parse(path):
    return [tuple(int(x, 16) for x in l.split()) for l in open(path) if l[:1] not in "[\n"]


def run_cheat(emu, codes, keys=()):
    """Gateway subset: 0/2 writes, 5 if-equal, DD key test, D0 end-if, D2 end-all, D3 offset."""
    off, skip = 0, 0
    for a, v in codes:
        t = a >> 28
        if skip:
            if a == 0xD0000000 or a == 0xD2000000:
                skip = 0 if a == 0xD2000000 else skip - 1
            elif t in (5, 0xD) and a >> 24 in (0x50, 0x51, 0xDD) or t == 5:
                skip += 1
            continue
        if a == 0xD3000000:
            off = v
        elif a == 0xD2000000:
            off = 0
        elif a == 0xD0000000:
            pass
        elif t == 5:
            ad = (a & 0x0FFFFFFF) + off
            if not (emu.host(ad) and emu.read(ad) == v):
                skip = 1
        elif a >> 24 == 0xDD:
            if not ("R" in keys and v == 0x100):
                skip = 1
        elif t == 0:
            emu.write((a & 0x0FFFFFFF) + off, v, 4)
        elif t == 2:
            emu.write((a & 0x0FFFFFFF) + off, v & 0xFF, 1)


if __name__ == "__main__":
    save = sys.argv[1]
    frames = int(sys.argv[2]) if len(sys.argv) > 2 else 6000
    codes = parse(CHEAT)
    caves, hooks = P.layout()
    emu = Emu3DS(os.path.join(ROOT, "roms", "Pokemon Omega Ruby.3ds"), savedir=save)
    for i in range(frames):
        emu.step("A" if i % 40 < 2 else None)
        try:
            run_cheat(emu, codes)
        except Exception:
            pass
        if i % 500 == 499:
            try:
                cro = [n for n, (a, o, w) in hooks.items() if P.CRO_LO <= a < P.CRO_HI]
                ok = [n for n in cro if emu.host(hooks[n][0]) and emu.read(hooks[n][0]) == hooks[n][2]]
                code = sum(emu.read(a) == w for a, w in caves.items())
                cb = [n for n, (a, o, w) in hooks.items() if not P.CRO_LO <= a < P.CRO_HI]
                cbok = sum(emu.read(hooks[n][0]) == hooks[n][2] for n in cb)
                print(i + 1, f"caves {code}/{len(caves)} code.bin hooks {cbok}/{len(cb)}",
                      f"CRO hooks {len(ok)}/{len(cro)} {sorted(set(cro) - set(ok)) if ok else ''}",
                      "flag", emu.read(P.FLAG, "u8"), flush=True)
            except Exception as ex:
                print(i + 1, "err", ex, flush=True)
    emu.save_state(os.path.join(save, "..", "field_rel.st"))
    emu.screenshot(os.path.join(save, "..", "field_rel.png"))
