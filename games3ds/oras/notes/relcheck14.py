"""Cold-boot check of the public v1.4 release (games3ds/oras/release14/<TID>, the folder players
copy): a fresh bench save dir with only that folder in load/mods and NO cheat. Boots mashing A,
prints every `every` VBlanks how many ran at 60 Hz, ENABLE and the loaded CROs, then (continue
mode, once in the field) walks both ways, with and without R held: 60 Hz throughout (R no longer
switches to 30). Walk speed is measured against the original with ab14.py, not here.

    .venv/bin/python games3ds/oras/notes/relcheck14.py continue [frames] [every]   # save -> field
    .venv/bin/python games3ds/oras/notes/relcheck14.py new [frames] [every]        # new-game intro
Save dirs: out/oras14/reltest/<mode>/save (copied from orig/save or nosave/save, regenerable).
"""
import os
import shutil
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
sys.path.insert(0, HERE)
import emu14  # noqa: E402
import patch60_14 as Q  # noqa: E402
from cros14 import loaded  # noqa: E402

TID = "000400000011C400"
mode = sys.argv[1]
frames = int(sys.argv[2]) if len(sys.argv) > 2 else (6000 if mode == "continue" else 3000)
every = int(sys.argv[3]) if len(sys.argv) > 3 else 250
src = os.path.join(ROOT, "out", "oras14", "orig" if mode == "continue" else "nosave", "save")
save = os.path.join(ROOT, "out", "oras14", "reltest", mode, "save")
shutil.rmtree(save, ignore_errors=True)
shutil.copytree(src, save)
mods = os.path.join(save, "Azahar", "load", "mods")
shutil.rmtree(mods, ignore_errors=True)
shutil.copytree(os.path.join(ROOT, "games3ds", "oras", "release14", TID), os.path.join(mods, TID))
cheats = os.path.join(save, "Azahar", "cheats")
assert not os.path.isdir(cheats) or not os.listdir(cheats), "cheats dir not empty"
log = os.path.join(ROOT, "out", "azahar", "azahar.log")
logstart = os.path.getsize(log) if os.path.exists(log) else 0

emu14.SAVE14 = save
emu = emu14.new_emu14()
n60 = 0
for i in range(frames):
    emu.step("A" if i % 40 < 2 else None)
    n60 += emu.read(Q.FLAG, "u8") == 0
    if i % every == every - 1:
        cros = sorted(c[:-4] for c in loaded(emu))
        print(f"{i + 1}: 60Hz {n60}/{every} ENABLE {emu.read(Q.ENABLE)} {' '.join(cros)}", flush=True)
        n60 = 0
emu.screenshot(os.path.join(ROOT, "out", "oras14", "shots", f"rel_{mode}.png"))
with open(log, errors="replace") as f:
    f.seek(logstart)
    print("LayeredFS patched:", sum("patched file" in l for l in f))
if mode == "continue":
    X = 0x0824A864
    emu.run(60)
    for keys in ("RIGHT", "RIGHT+R", "LEFT", "LEFT+R"):
        x0, flags = emu.read(X, "f32"), []
        for _ in range(56):
            emu.step(keys)
            flags.append(emu.read(Q.FLAG, "u8"))
        print(f"{keys:8s} dX {emu.read(X, 'f32') - x0:+.1f} per 56 VBlanks, 60Hz {flags.count(0)}/56,"
              f" ENABLE {emu.read(Q.ENABLE)}")
        emu.run(20)
    print("after release of R: flag", emu.read(Q.FLAG, "u8"))
