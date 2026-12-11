"""Special-move cutscene bench: replay an autoplay state with the same taps (left command button every
90 frames, phase = the state's frame number) and print per frame: cutscene flag 0x330C24, engine delta,
gate FLAG, and whether the top screen changed. Original, or patched (patch60, or --p addr=word ...).

    .venv/bin/python games3ds/ie123/notes/cut.py <state> <phase> <frames> [--patch] [--from a] [--shots a-b:step]
        [--w addr[:type],...] [--force a-b (FLAG=2 each frame)] [--npy (top screen per frame, subsampled, to out/ie123/cut/<tag>.npy)] [--p addr=word ...]
"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ie import make_emu, screens, OUT  # noqa: E402
import numpy as np


def run(st, phase, n, patch=None, words=(), shots=None, tag="c", hook=None, force=None, frames=None):
    emu = make_emu(st)
    if patch == "p60":
        from patch60 import apply
        apply(emu)
    elif patch:
        for a, w in patch.items():
            emu.write(a, w, 4)
    if hook:
        hook(emu)
    prev = screens(emu)[0]; rows = []
    for f in range(1, n + 1):
        emu.touch = (50, 220) if (phase + f) % 90 < 6 else None
        if force and force[0] <= f <= force[1]:
            emu.write(0x42F5A0, 2, 4)
        emu.step(None)
        cur = screens(emu)[0]
        row = [f, emu.read(0x330C24), emu.read(0x08609B80), emu.read(0x42F5A0), int(cur != prev)]
        row += [emu.read(a, t) for a, t in words]
        rows.append(row); prev = cur
        if frames is not None:
            frames.append(np.frombuffer(cur, np.uint8)[::64].copy())
        if shots and shots[0] <= f <= shots[1] and (f - shots[0]) % shots[2] == 0:
            emu.screenshot(os.path.join(OUT, "cut", f"{tag}_{f:05d}.png"))
    return rows


if __name__ == "__main__":
    a = sys.argv[1:]
    opt = lambda k, d: a[a.index(k) + 1] if k in a else d
    st, phase, n = a[0], int(a[1]), int(a[2])
    patch = None
    if "--patch" in a:
        patch = "p60"
    if "--p" in a:
        patch = {int(x.split("=")[0], 0): int(x.split("=")[1], 0) for x in a[a.index("--p") + 1:]}
    words = []
    for x in opt("--w", "").split(","):
        if x:
            ad, _, t = x.partition(":")
            words.append((int(ad, 0), t or "s32"))
    sh = opt("--shots", None)
    shots = None
    if sh:
        r, s = sh.split(":"); lo, hi = r.split("-"); shots = (int(lo), int(hi), int(s))
        os.makedirs(os.path.join(OUT, "cut"), exist_ok=True)
    fo = opt("--force", None)
    fo = tuple(int(x) for x in fo.split("-")) if fo else None
    fr_ = [] if "--npy" in a else None
    rows = run(st, phase, n, patch, words, shots, opt("--tag", "c"), force=fo, frames=fr_)
    if fr_ is not None:
        os.makedirs(os.path.join(OUT, "cut"), exist_ok=True)
        np.save(os.path.join(OUT, "cut", opt("--tag", "c") + ".npy"), np.array(fr_))
    fr = int(opt("--from", "1"))
    cs = [r[0] for r in rows if r[1] == 2]
    print(f"cutscene flag==2 frames: {cs[0] if cs else '-'}..{cs[-1] if cs else '-'} ({len(cs)})")
    line = ""
    for r in rows[fr - 1:]:
        if "--rows" in a:
            print(" ".join(str(v) for v in r))
        line += str(r[4])
    for i in range(0, len(line), 60):
        print(f"{fr + i:5d} {line[i:i+60]} {line[i:i+60].count('1')}")
