"""Advance the IE 1-2-3 bench from a state (or boot) with a key script, save a state and screenshots.

    .venv/bin/python games3ds/ie123/notes/drive.py <in_state|boot> <out_state|-> <script> [shot_every]

script: comma-separated steps "KEYS*frames" (KEYS "-" = nothing, "A+UP" etc.),
"mash:KEY:frames" = tap KEY 2 frames every 20, "touch:X:Y*frames" = touch the bottom screen.
shot_every: also save a screenshot every N frames to out/ie123/drive_<frame>.png.
Uses the bench save dir out/ie123/save (player's save installed there).
"""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
sys.path.insert(0, os.path.join(ROOT, "games3ds", "tools"))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ie import make_emu  # noqa: E402

ROM = os.path.join(ROOT, "roms", "Inazuma Eleven 1-2-3.3ds")
OUT = os.path.join(ROOT, "out", "ie123")


def main():
    src, dst, script = sys.argv[1:4]
    every = int(sys.argv[4]) if len(sys.argv) > 4 else 0
    emu = make_emu(None if src == "boot" else src, new3ds=os.environ.get("OLD3DS") is None)

    def tick(keys=None):
        emu.step(keys)
        if every and emu.frame % every == 0:
            emu.screenshot(os.path.join(OUT, f"drive_{emu.frame:06d}.png"))

    for step in script.split(","):
        emu.touch = None
        if step.startswith("mash:"):
            _, key, n = step.split(":")
            for i in range(int(n)):
                tick(key if i % 20 < 2 else None)
            continue
        keys, n = step.rsplit("*", 1)
        if keys.startswith("touch:"):
            _, x, y = keys.split(":")
            emu.touch = (int(x), int(y))
            keys = "-"
        for _ in range(int(n)):
            tick(None if keys == "-" else keys)
    emu.touch = None
    if dst != "-":
        emu.save_state(dst)
    shot = os.path.join(OUT, "last.png")
    emu.screenshot(shot)
    print(f"{emu.frame} frames, shot {shot}")


if __name__ == "__main__":
    main()
