"""Original vs patched memory dumps per VBlank from the same state and key script (IE2 by default).

    .venv/bin/python games3ds/ie123/notes/abdump.py <state> "<KEYS*n,mash:K:n,...>" <lo-hi,...> [--game 1|2] [--tag t]

Writes out/ie123/abdump/<tag>_{orig,patch}.npy: uint8 array [VBlank, bytes of all ranges concatenated],
row 0 = right after loading (before the first VBlank). Analyse with numpy (`load(tag)` below returns
(orig, patch, ranges)). Patch words as abshot.py (EXTRA= adds words). Each build runs in its own process.
"""
import os, subprocess, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from abshot import words, seq, opt, ROOT  # noqa: E402

DIR = os.path.join(ROOT, "out", "ie123", "abdump")


def load(tag):
    a = np.load(os.path.join(DIR, f"{tag}_orig.npy"))
    b = np.load(os.path.join(DIR, f"{tag}_patch.npy"))
    rng = [tuple(int(x, 16) for x in r.split("-")) for r in open(os.path.join(DIR, f"{tag}.ranges")).read().split(",")]
    return a, b, rng


def addr_of(rng, off):
    for lo, hi in rng:
        if off < hi - lo:
            return lo + off
        off -= hi - lo


def child(which, st, script, rng, tag):
    import patch60 as P
    w = words() if which == "patch" else {}
    from ie import make_emu
    emu = make_emu(st, new3ds="--old" not in sys.argv)
    for a, (_, n) in w.items():
        emu.write(a, n, 4)
    if w:
        emu.write(P.FLAG, 0, 4)
    keys = seq(script)
    rows = []

    def snap():
        rows.append(np.frombuffer(b"".join(emu.read_bytes(lo, hi - lo) for lo, hi in rng), np.uint8))
    snap()
    for k in keys:
        if k and k.startswith("touch:"):
            emu.touch = tuple(int(v) for v in k.split(":")[1:3]); emu.run(1)
        else:
            emu.touch = None; emu.run(1, keys=k)
        snap()
    np.save(os.path.join(DIR, f"{tag}_{which}.npy"), np.array(rows))


def main():
    vals = {opt("--game"), opt("--tag"), opt("--child")}
    args = [a for a in sys.argv[1:] if not a.startswith("--") and a not in vals]
    st, script, rs = args[:3]
    rng = [tuple(int(x, 0) for x in r.split("-")) for r in rs.split(",")]
    tag = opt("--tag", "d")
    os.makedirs(DIR, exist_ok=True)
    if "--child" in sys.argv:
        child(opt("--child"), st, script, rng, tag)
        return
    open(os.path.join(DIR, f"{tag}.ranges"), "w").write(",".join(f"{lo:X}-{hi:X}" for lo, hi in rng))
    ps = [subprocess.Popen([sys.executable, __file__] + sys.argv[1:] + ["--child", w]) for w in ("orig", "patch")]
    for p in ps:
        p.wait()
    print("wrote", os.path.join("out/ie123/abdump", tag + "_{orig,patch}.npy"))


if __name__ == "__main__":
    main()
