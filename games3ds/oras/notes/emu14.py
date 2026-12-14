"""Bench emulator for Omega Ruby v1.4: the v1.0 cartridge + the v1.4 update installed in the
virtual SD of `out/oras14/bench/save` (Azahar loads the update's code.bin and RomFS).
Emu3DS finds guest memory by the first code page, which is v1.4's here.

    from emu14 import new_emu14; emu = new_emu14()
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
sys.path.insert(0, os.path.join(ROOT, "games3ds", "tools"))
import emu3ds  # noqa: E402

SAVE14 = os.path.join(ROOT, "out", "oras14", "bench", "save")
CODE14 = os.path.join(ROOT, "out", "oras14", "code.bin")
ROM = os.path.join(ROOT, "roms", "Pokemon Omega Ruby.3ds")


def new_emu14(**kw):
    emu3ds._code_page = lambda rom: open(CODE14, "rb").read(0x1000)
    return emu3ds.Emu3DS(ROM, savedir=SAVE14, **kw)
