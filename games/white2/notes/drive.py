"""Drive the game from a state (or boot) with scripted inputs; save a state and screenshot.

    python drive.py <from: boot|state path> <to state path> "<script>" [shot.png]
script: space-separated items: N (wait N frames), KEY:N (hold KEY N frames), KEY (tap 6 frames + 20 wait),
        KEYxM (tap M times), touch:x,y (tap the touch screen 6 frames + 20 wait)
"""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "../../../tools"))
from ds import Emu

src, dst, script = sys.argv[1], sys.argv[2], sys.argv[3]
shot = sys.argv[4] if len(sys.argv) > 4 else None
emu = Emu("roms/Pokemon - White Version 2.nds")
if src != "boot":
    emu.load_state(src)

def touch(x, y, n):
    emu.e.input.touch_set_pos(x, y)
    for _ in range(n):
        emu.step()
    emu.e.input.touch_release()

for item in script.split():
    if item.isdigit():
        for _ in range(int(item)):
            emu.step()
    elif item.startswith("touch:"):
        x, y = map(int, item[6:].split(","))
        touch(x, y, 6)
        for _ in range(20):
            emu.step()
    elif ":" in item:
        k, n = item.split(":")
        for _ in range(int(n)):
            emu.step(k.split("+"))
    else:
        k, m = (item.split("x") + ["1"])[:2] if "x" in item and item.split("x")[-1].isdigit() else (item, "1")
        for _ in range(int(m)):
            for _ in range(6):
                emu.step(k.split("+"))
            for _ in range(20):
                emu.step()
if dst != "-":
    emu.save_state(dst)
if shot:
    emu.screenshot(shot)
print("ok frame", emu.frame)
