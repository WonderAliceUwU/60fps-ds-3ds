"""Original vs patched screenshots of a scene at the same VBlanks, side by side (IE2 by default).

    .venv/bin/python games3ds/ie123/notes/abshot.py <state> "<KEYS*n,mash:K:n,...>" <v1,v2,...> [--game 1|2] [--tag t]

Runs the script from the state twice (original, then patched; each in its own process because the core is a
singleton; patch words are computed BEFORE the emulator starts) and writes out/ie123/abshot/<tag>_<vblank>.png
with the original on the left and the patched run on the right (400x480 each: top screen over bottom screen).
EXTRA="0xADDR=0xWORD,..." adds words to the patched run, as in menucmp.py.
"""
import os, subprocess, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

opt = lambda k, d=None: sys.argv[sys.argv.index(k) + 1] if k in sys.argv else d  # noqa: E731
GAME = opt("--game", "2")
TAG = opt("--tag", "ab")
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
DIR = os.path.join(ROOT, "out", "ie123", "abshot")


def words():
    import patch60 as P
    if GAME == "2":
        import ie2_match
        w = dict(ie2_match.bench_patches())
    else:
        w = dict(P.patches())
    for kv in filter(None, os.environ.get("EXTRA", "").split(",")):
        a, v = (int(x, 0) for x in kv.split("="))
        w[a] = (None, v)
    return w


def seq(script):
    out = []
    for step in script.split(","):
        if step.startswith("mash:"):
            _, k, n = step.split(":")
            out += [k if i % 20 < 2 else None for i in range(int(n))]
        else:
            k, n = step.rsplit("*", 1)
            out += [None if k == "-" else k] * int(n)
    return out


def child(which, st, script, shots):
    import patch60 as P
    w = words() if which == "patch" else {}
    from ie import make_emu
    emu = make_emu(st, new3ds="--old" not in sys.argv)
    for a, (_, n) in w.items():
        emu.write(a, n, 4)
    if w:
        emu.write(P.FLAG, 0, 4)
    want = set(shots)
    keys = seq(script)
    for f in range(1, max(shots) + 1):
        emu.run(1, keys=keys[f - 1] if f - 1 < len(keys) else None)
        if f in want:
            emu.screenshot(os.path.join(DIR, f".{TAG}_{which}_{f}.png"))


def main():
    vals = {opt("--game"), opt("--tag"), opt("--child")}
    args = [a for a in sys.argv[1:] if not a.startswith("--") and a not in vals]
    st, script, shots = args[0], args[1], [int(x) for x in args[2].split(",")]
    os.makedirs(DIR, exist_ok=True)
    if "--child" in sys.argv:
        child(opt("--child"), st, script, shots)
        return
    procs = [subprocess.Popen([sys.executable, __file__] + sys.argv[1:] + ["--child", w]) for w in ("orig", "patch")]
    for p in procs:
        p.wait()
    from PIL import Image
    for f in shots:
        a = Image.open(os.path.join(DIR, f".{TAG}_orig_{f}.png"))
        b = Image.open(os.path.join(DIR, f".{TAG}_patch_{f}.png"))
        im = Image.new("RGB", (a.width * 2 + 8, a.height), (255, 0, 255))
        im.paste(a, (0, 0))
        im.paste(b, (a.width + 8, 0))
        im.save(os.path.join(DIR, f"{TAG}_{f}.png"))
    print("wrote", ", ".join(f"out/ie123/abshot/{TAG}_{f}.png" for f in shots))


if __name__ == "__main__":
    main()
