"""Advance the bench from a state with a key script, then save a state and a screenshot.

    .venv/bin/python games3ds/oras/notes/drive.py <in_state|boot> <out_state> <script>

script: comma-separated steps "KEYS*frames" (KEYS may be "-" for nothing, "A+UP" etc.),
or "mash:KEY:frames" = tap KEY 2 frames every 20 for that many frames.
Example: "DOWN*4,-*20,A*4,-*120,mash:A:600"
"""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
sys.path.insert(0, os.path.join(ROOT, "games3ds", "tools"))
from emu3ds import Emu3DS  # noqa: E402

src, dst, script = sys.argv[1:4]
emu = Emu3DS(os.path.join(ROOT, "roms", "Pokemon Omega Ruby.3ds"))
if src != "boot":
    emu.load_state(src)
for step in script.split(","):
    if step.startswith("mash:"):
        _, key, n = step.split(":")
        for i in range(int(n)):
            emu.step(key if i % 20 < 2 else None)
    else:
        keys, n = step.split("*")
        emu.run(int(n), None if keys == "-" else keys)
emu.save_state(dst)
shot = os.path.join(ROOT, "out", "oras", os.path.basename(dst).split(".")[0] + ".png")
emu.screenshot(shot)
print(f"{emu.frame} frames, flag={emu.read(0x08C650C1, 'u8')}, shot {shot}")
