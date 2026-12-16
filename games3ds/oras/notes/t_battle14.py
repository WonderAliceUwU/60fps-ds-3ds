"""v1.4 battle timing: original 30 Hz vs patch60_14 + forced 60 Hz, from states/battle14.st.

Plays `keys` (spec "KEY*frames,..." with NONE for no input) and logs, per VBlank, a small
signature of the bottom screen. A phase ends when the bottom screen first matches the reference
image (`--ref` = bottom screen of the original at its end, saved by the orig run), so both modes
are timed to the same screen (e.g. the command menu).

    .venv/bin/python games3ds/oras/notes/t_battle14.py <ref|orig|patch> <frames> [keys]
ref = original run that saves its final bottom screen as the reference (out/oras14/shots/bref.png);
orig/patch print the VBlank where the bottom screen first equals it. Shots every 100 VBlanks.
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
sys.path.insert(0, HERE)
from PIL import Image, ImageChops  # noqa: E402

import emu14  # noqa: E402
import patch60_14 as Q  # noqa: E402

mode, frames = sys.argv[1], int(sys.argv[2])
plan = []
for part in (sys.argv[3].split(",") if len(sys.argv) > 3 else []):
    k, n = part.split("*")
    plan += [None if k == "NONE" else k] * int(n)
SHOTS = os.path.join(ROOT, "out", "oras14", "shots")
REF = os.path.join(SHOTS, "bref.png")
tmp = os.path.join(SHOTS, f"_b{os.getpid()}.png")

emu = emu14.new_emu14()
emu.run(1)
emu.load_state(os.path.join(ROOT, "games3ds", "oras", "states", "battle14.st"))
if mode == "patch":
    from ab14 import apply14
    import patch60_14 as Q14
    excl = set(os.environ.get("EXCL", "").split(","))  # bench: drop these hooks
    print("hooks", len(apply14(emu, [h for h in Q14.HOOKS if h not in excl])[0]))
ref = Image.open(REF).convert("RGB") if mode != "ref" else None
hit = None
for f in range(frames):
    if mode == "patch":
        if not hasattr(Q, "CODE_ENABLER"):  # builds before VBL's own enabler: emulate the cheat
            emu.write(Q.FLAG, 0, 1)
    emu.step(plan[f] if f < len(plan) else None)
    if ref is not None and hit is None and f >= len(plan):
        emu.screenshot(tmp)
        bot = Image.open(tmp).convert("RGB").crop((40, 240, 360, 480))
        diff = ImageChops.difference(bot, ref).convert("L").point(lambda v: 255 if v > 40 else 0)
        if diff.histogram()[255] < 0.03 * bot.width * bot.height:  # menu glints animate
            hit = f + 1
            break
    if f % 100 == 99:
        emu.screenshot(os.path.join(SHOTS, f"b{mode}_{f + 1}.png"))
emu.screenshot(tmp)
if mode == "ref":
    Image.open(tmp).convert("RGB").crop((40, 240, 360, 480)).save(REF)
os.remove(tmp)
print(mode, "end at", hit, "flag", emu.read(Q.FLAG, "u8"))
