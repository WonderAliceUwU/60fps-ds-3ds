"""Original vs patched from the same state, same VBlanks and inputs: side-by-side sheet + diffs.

    .venv/bin/python games3ds/ie123/notes/ab.py <state> <frames> <keys|-|KEY@a-b;...> [--every N] [--old] [--tag t]
        [--p addr=word ...]   (default patch: P60 below)

Writes out/ie123/ab_<tag>.png (rows = checkpoints, left original, right patched) and prints, per
checkpoint, the mean abs pixel difference of each screen between original and patched.
"""
import os, subprocess, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ie import OUT  # noqa: E402

from patch60 import patches  # noqa: E402
P60 = {a: n for a, (o, n) in patches().items()}  # default patch: the whole current patch60


def child(st, n, keys, every, old, patch, prefix):
    from ie import make_emu
    emu = make_emu(st, new3ds=not old)
    for a, w in patch.items():
        emu.write(a, w, 4)
    from trace import keys_at
    for f in range(1, n + 1):
        emu.step(keys_at(keys or "-", f))
        if f % every == 0:
            emu.screenshot(f"{prefix}_{f:05d}.png")


if __name__ == "__main__":
    a = sys.argv[1:]
    if a[0] == "--child":
        st, n, keys, every, old, prefix = a[1], int(a[2]), a[3], int(a[4]), a[5] == "1", a[6]
        patch = {int(x.split("=")[0], 0): int(x.split("=")[1], 0) for x in a[7:]}
        child(st, n, keys, every, old, patch, prefix); sys.exit()
    opt = lambda k, d: a[a.index(k) + 1] if k in a else d
    st, n, keys = a[0], int(a[1]), a[2]
    every, old, tag = int(opt("--every", "30")), "--old" in a, opt("--tag", "x")
    ps = a[a.index("--p") + 1:] if "--p" in a else [f"{k:#x}={v:#x}" for k, v in P60.items()]
    d = os.path.join(OUT, "ab"); os.makedirs(d, exist_ok=True)
    for side, patch in (("o", []), ("p", ps)):
        subprocess.run([sys.executable, __file__, "--child", st, str(n), keys, str(every), "1" if old else "0",
                        os.path.join(d, f"{tag}_{side}")] + patch, check=True)
    from PIL import Image
    rows = []
    for f in range(every, n + 1, every):
        o = np.asarray(Image.open(os.path.join(d, f"{tag}_o_{f:05d}.png")).convert("RGB"), dtype=np.int16)
        p = np.asarray(Image.open(os.path.join(d, f"{tag}_p_{f:05d}.png")).convert("RGB"), dtype=np.int16)
        h = o.shape[0] // 2
        print(f"{f:5d} top {np.abs(o[:h] - p[:h]).mean():6.2f} bot {np.abs(o[h:] - p[h:]).mean():6.2f}")
        rows.append(np.concatenate([o, np.zeros((o.shape[0], 8, 3), np.int16), p], 1))
    sheet = np.concatenate(rows, 0).astype(np.uint8)
    img = Image.fromarray(sheet)
    img = img.resize((img.width // 2, img.height // 2))
    img.save(os.path.join(OUT, f"ab_{tag}.png"))
