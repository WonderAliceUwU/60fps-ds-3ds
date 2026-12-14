"""Boot Omega Ruby v1.4 (no mod: out/oras14/orig/save = the bench save dir without load/mods),
mash A through title/Continue into the field and save a state (cheats off).

    .venv/bin/python games3ds/oras/notes/boot14.py <out_state> [frames]
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
sys.path.insert(0, HERE)
import emu14  # noqa: E402

emu14.SAVE14 = os.path.join(ROOT, "out", "oras14", "orig", "save")
out = sys.argv[1]
frames = int(sys.argv[2]) if len(sys.argv) > 2 else 6000
emu = emu14.new_emu14()
for i in range(frames):
    emu.step("A" if i % 40 < 2 else None)
    if i % 1000 == 999:
        emu.screenshot(os.path.join(ROOT, "out", "oras14", "shots", f"o_{i + 1}.png"))
        print(i + 1, "flag", emu.read(0x08C690A1, "u8"), flush=True)
emu.save_state(out)
print("saved", out)
