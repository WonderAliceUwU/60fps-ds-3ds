"""Boot IE 1-2-3 with the built mod (build_mod.py) in a separate bench save dir (player's save copied),
follow a drive.py-style script and report whether the mod's words are in RAM.

    .venv/bin/python games3ds/ie123/notes/modboot.py "<script>" [out_state] [--old]
Script steps like drive.py: "KEYS*n", "mash:KEY:n", "touch:X:Y*n". Screenshot every 300 VBlanks to
out/ie123/modtest/boot_<n>.png.
"""
import os, shutil, sys
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(ROOT, "games3ds", "tools"))
from emu3ds import Emu3DS, OPTIONS  # noqa: E402
import patch60 as P  # noqa: E402
import build_mod as B  # noqa: E402

T = os.path.join(ROOT, "out", "ie123", "modtest")
SAVE = os.path.join(T, "save")


def setup():
    if not os.path.exists(SAVE):
        shutil.copytree(os.path.join(ROOT, "out", "ie123", "save"), SAVE)
    B.install(os.path.join(SAVE, "Azahar"))


def status(emu):
    out = []
    for a, (o, n) in sorted(P.patches().items()):
        if not emu.host(a):
            out.append(f"{a:08X}:unmapped"); continue
        v = emu.read(a)
        out.append(f"{a:08X}:{'mod' if v == n else 'orig' if v == o else hex(v)}")
    return " ".join(out)


if __name__ == "__main__":
    setup()
    opts = dict(OPTIONS)
    if "--old" not in sys.argv:
        opts["citra_is_new_3ds"] = "New 3DS"
    emu = Emu3DS(B.ROM, options=opts, savedir=SAVE)
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    script, dst = args[0], (args[1] if len(args) > 1 else None)
    n = [0]

    def tick(keys=None):
        emu.step(keys); n[0] += 1
        if n[0] % 300 == 0:
            emu.screenshot(os.path.join(T, f"boot_{n[0]:05d}.png"))
    for step in script.split(","):
        emu.touch = None
        if step.startswith("mash:"):
            _, key, k = step.split(":")
            for i in range(int(k)):
                tick(key if i % 20 < 2 else None)
            continue
        keys, k = step.rsplit("*", 1)
        if keys.startswith("touch:"):
            _, x, y = keys.split(":"); emu.touch = (int(x), int(y)); keys = "-"
        for _ in range(int(k)):
            tick(None if keys == "-" else keys)
    emu.touch = None
    emu.screenshot(os.path.join(T, "last.png"))
    if dst:
        emu.save_state(dst)
        emu.load_state(dst)  # refreshes the page table cache
    print(n[0], "frames;", status(emu))
    sw = []
    for _ in range(60):
        emu.step(None); sw.append(emu.read(0x2B3B00))
    print("buffer swaps in 60 VBlanks:", len(set(sw)), "FLAG", emu.read(P.FLAG))
