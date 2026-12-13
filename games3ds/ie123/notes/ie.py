"""Common bench setup for IE 1-2-3. The player's Retroid runs Azahar in New 3DS mode, so its .cst states
only load with citra_is_new_3ds = New 3DS (Old 3DS fails an assertion in kernel/memory.cpp)."""
import os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
sys.path.insert(0, os.path.join(ROOT, "games3ds", "tools"))
from emu3ds import Emu3DS, OPTIONS  # noqa: E402

ROM = os.path.join(ROOT, "roms", "Inazuma Eleven 1-2-3.3ds")
OUT = os.path.join(ROOT, "out", "ie123")
STATES = os.path.join(ROOT, "games3ds", "ie123", "states")


def make_emu(state=None, new3ds=True, debug=False):
    opts = dict(OPTIONS)
    if new3ds:
        opts["citra_is_new_3ds"] = "New 3DS"
    # IE_SAVEDIR=<dir under out/ie123> picks another bench save copy (e.g. save_ie2_1212, IE2 with encounters)
    save = os.path.join(OUT, os.environ.get("IE_SAVEDIR", "save"))
    emu = Emu3DS(ROM, options=opts, savedir=save, debug=debug)
    emu.run(1)
    if state:
        emu.load_state(state)
    return emu


def screens(emu):
    """(top, bottom) raw bytes of the current frame (default layout: 400x240 over 320x240)."""
    data, w, h, pitch = emu.fb
    return data[:pitch * (h // 2)], data[pitch * (h // 2):]
