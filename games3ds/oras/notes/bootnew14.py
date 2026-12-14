"""Boot Omega Ruby v1.4 with NO save (out/oras14/nosave/save = orig/save minus the game save),
mash A and save a state + screenshot every `every` VBlanks, to reach the new-game intro
(DllSangoIntro) and its cutscenes. Cheats off, no mod.

    .venv/bin/python games3ds/oras/notes/bootnew14.py <out dir> [frames] [every]
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
sys.path.insert(0, HERE)
import emu14  # noqa: E402

emu14.SAVE14 = os.path.join(ROOT, "out", "oras14", "nosave", "save")
out = sys.argv[1]
frames = int(sys.argv[2]) if len(sys.argv) > 2 else 8000
every = int(sys.argv[3]) if len(sys.argv) > 3 else 500
os.makedirs(out, exist_ok=True)
emu = emu14.new_emu14()
for i in range(frames):
    emu.step("A" if i % 40 < 2 else None)
    if i % every == every - 1:
        emu.screenshot(os.path.join(out, f"n_{i + 1}.png"))
        emu.save_state(os.path.join(out, f"n_{i + 1}.st"))
        print(i + 1, "flag", emu.read(0x08C690A1, "u8"), flush=True)
