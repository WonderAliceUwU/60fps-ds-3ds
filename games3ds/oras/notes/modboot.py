"""Boot ORAS with the mod (build_mod.py) installed in a separate bench save dir, mash A through
title/Continue into the field, emulate the enabler cheat every VBlank, save a state.

    .venv/bin/python games3ds/oras/notes/modboot.py <out_state> [frames] [--no-enabler] [--build]
Prints, every 500 VBlanks, whether the field/battle CRO hooks are in RAM and the 60 Hz flag;
screenshots to out/oras/modtest/boot_<n>.png.
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(ROOT, "games3ds", "tools"))
from emu3ds import Emu3DS  # noqa: E402
import patch60 as P  # noqa: E402

SAVE = os.path.join(ROOT, "out", "oras", "modtest", "save")
INSTALLED = os.path.join(SAVE, "Azahar", "load", "mods", "000400000011C400")  # mod under test


def _built_word(cro, addr):
    """The word the built mod (out/oras/mod) has at a CRO address (the bench must match the mod
    actually installed, not the current patch60.py)."""
    import struct
    import build_mod as B
    d = open(os.path.join(INSTALLED, "romfs", cro), "rb").read()
    return struct.unpack_from("<I", d, addr - B.CRO_BASE)[0]


DUR = P.HOOKS["DUR"][0], _built_word("DllField.cro", P.HOOKS["DUR"][0])
MOTB = P.HOOKS["MOTB"][0] - 4, _built_word("DllBattle.cro", P.HOOKS["MOTB"][0] - 4)


def hooked(emu, at_new):
    a, w = at_new
    return bool(emu.host(a)) and emu.read(a) == w


def enabler(emu, r_held=False):
    """The enabler cheat: 60 Hz while a patched CRO is loaded (R held = 30)."""
    if hooked(emu, DUR) or hooked(emu, MOTB):
        emu.write(P.FLAG, 1 if r_held else 0, 1)


def new_emu():
    return Emu3DS(os.path.join(ROOT, "roms", "Pokemon Omega Ruby.3ds"), savedir=SAVE)


if __name__ == "__main__":
    if "--build" in sys.argv:  # rebuild from the current patch60.py and install into SAVE
        import build_mod as B
        B.build()
        B.install(os.path.join(SAVE, "Azahar"))
    out = sys.argv[1]
    frames = int(sys.argv[2]) if len(sys.argv) > 2 and sys.argv[2].isdigit() else 6000
    use = "--no-enabler" not in sys.argv
    emu = new_emu()
    for i in range(frames):
        emu.step("A" if i % 40 < 2 else None)
        if use:
            enabler(emu)
        if i % 500 == 499:
            emu.screenshot(os.path.join(ROOT, "out", "oras", "modtest", f"boot_{i + 1}.png"))
            print(i + 1, "field", hooked(emu, DUR), "battle", hooked(emu, MOTB),
                  "flag", emu.read(P.FLAG, "u8"), flush=True)
    emu.save_state(out)
    print("saved", out)
