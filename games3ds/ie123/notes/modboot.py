"""Boot IE 1-2-3 with the built mod (build_mod.py) in a separate bench save dir (player's save copied),
follow a drive.py-style script and report whether the mod's words are in RAM.

    .venv/bin/python games3ds/ie123/notes/modboot.py "<script>" [out_state] [--old]
Script steps like drive.py: "KEYS*n", "mash:KEY:n", "touch:X:Y*n", plus "enc:N" (random walk outdoors, up to N
VBlanks, until the top-screen map changes = a random-encounter match starts, like encounter.py) and
"tap:X:Y:n" (tap every 90 VBlanks for n VBlanks). Screenshot every 300 VBlanks to out/ie123/modtest/boot_<n>.png.
Cold boot into a match (session 6): "mash:A:3600,enc:20000,mash:A:2400" (field, encounter, kick-off and play).
Ends with the match counters (0x8622C60, clock 0x8639EE0) over 60 VBlanks when a match is running.
IE2 (`--ie2`): save copy of out/ie123/save_ie2_1212 (modtest/save_ie2), words of ie2_field + ie2_match checked
(summary counts), IE2 clock 0x8593A88. Cold boot to an IE2 encounter: "mash:A:1100,-*100,mash:A:1500,touch:265:60*6,
-*60,touch:265:60*6,mash:A:2400,enc:20000,mash:A:2400,touch:160:217*8,-*400,tap:50:220:900" (menu, IE2, field,
encounter, Empezar, play). Match updates at 60 = VBlanks where LPAR flipped with FLAG 2 (both games).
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
IE2 = "--ie2" in sys.argv
SAVE = os.path.join(T, "save_ie2" if IE2 else "save")
SRC = os.environ.get("IE_SAVESRC")   # other save under out/ie123 (e.g. save_ie2_1215): own copy modtest/<name>
if SRC:
    SAVE = os.path.join(T, SRC)


def setup():
    if not os.path.exists(SAVE):
        shutil.copytree(os.path.join(ROOT, "out", "ie123", SRC or ("save_ie2_1212" if IE2 else "save")), SAVE)
    B.install(os.path.join(SAVE, "Azahar"))


def status(emu):
    if IE2:
        import ie2_field, ie2_match
        p = dict(ie2_field.cro_patches()); p.update(ie2_match.patches())
        c = {}
        for a, (o, n) in p.items():
            v = emu.read(a) if emu.host(a) else None
            k = "unmapped" if v is None else "mod" if v == n else "orig" if v == o else "other"
            c[k] = c.get(k, 0) + 1
        return f"IE2 words: {c}"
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
    n, live = [0], [0, 0]
    CLOCK = 0x8593A88 if IE2 else 0x8639EE0

    def tick(keys=None):
        emu.step(keys); n[0] += 1
        c = emu.read(P.LPAR)
        if len(live) > 2 and c != live[2]:
            live[0] += emu.read(P.FLAG) == 2    # LPAR flips once per 60 Hz match update (live play, duels)
        if len(live) > 3:
            live[1] += emu.read(CLOCK) != live[3]
        live[2:] = [c, emu.read(CLOCK)]
        if n[0] % 300 == 0:
            emu.screenshot(os.path.join(T, f"boot_{n[0]:05d}.png"))
    import random
    import numpy as np
    random.seed(1)

    def topmap():
        data, w, h, pitch = emu.fb
        a = np.frombuffer(bytes(data[:pitch * (h // 2)]), dtype=np.uint8).reshape(h // 2, pitch)
        return a[25:215, 4 * 75:4 * 325].astype(np.int16).mean()
    for step in script.split(","):
        emu.touch = None
        if step.startswith("enc:"):
            base, k = topmap(), 0
            while k < int(step[4:]):
                d = random.choice(["UP", "DOWN", "LEFT", "RIGHT", "UP+LEFT", "UP+RIGHT", "DOWN+LEFT", "DOWN+RIGHT"])
                for _ in range(random.randint(40, 160)):
                    tick(d + "+B"); k += 1
                if abs(topmap() - base) > 25:
                    break
            print("encounter after", k, "VBlanks" if k < int(step[4:]) else "(none)")
            continue
        if step.startswith("tap:"):
            _, x, y, k = step.split(":")
            for i in range(int(k)):
                emu.touch = (int(x), int(y)) if i % 90 < 6 else None
                tick(None)
            continue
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
    print("60 Hz match updates:", live[0], "VBlanks with the match clock moving:", live[1])
    sw = []
    for _ in range(60):
        emu.step(None); sw.append(emu.read(0x2B3B00))
    print("buffer swaps in 60 VBlanks:", len(set(sw)), "FLAG", emu.read(P.FLAG))
    k0 = emu.read(CLOCK)
    for _ in range(60):
        emu.step(None)
    print("clock +", (emu.read(CLOCK) - k0) & 0xFFFFFFFF, "in 60 VBlanks")
