"""Find what still runs at 2x: per heap word, compare its rate of change at 30 Hz (original) and at
60 Hz forced + patch60, over the same number of VBlanks from the same state.

    .venv/bin/python games3ds/oras/notes/rate2x.py <state> [frames] [keys] [--top N]

For each word: number of VBlanks in which it changed, and (when it holds a sane float) the summed
|delta|. Prints words whose 60+patch rate is ~2x the original (still too fast), grouped by 4 KiB page,
and a few ~0.5x (over-scaled). Each mode runs in its own process (code patches before JIT).
Results cached as out/oras/rate_<mode>.npz (~60 MB each, delete when done).
"""
import os
import subprocess
import sys

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
HERE = os.path.dirname(os.path.abspath(__file__))
FLAG = 0x08C650C1


def child(state, mode, frames, keys, out):
    sys.path[:0] = [os.path.join(ROOT, "games3ds", "tools"), HERE]
    from emu3ds import Emu3DS
    from heap import Heap
    flag = FLAG
    if os.environ.get("V14"):  # v1.4: emu14 + patch60_14 (BASES="DllSequence.cro=0x6F3000,...")
        import emu14
        import patch60_14
        from ab14 import apply14
        flag = patch60_14.FLAG
        emu = emu14.new_emu14()
        emu.run(1)
        emu.load_state(state)
        if mode == "patch":
            b = dict(x.split("=") for x in os.environ.get("BASES", "").split(",") if x)
            print("hooks:", ",".join(apply14(emu, bases={k: int(v, 16) for k, v in b.items()})[0]))
        mode = mode + "14"
    else:
        emu = Emu3DS(os.path.join(ROOT, "roms", "Pokemon Omega Ruby.3ds"))
        emu.run(1)
        emu.load_state(state)
    if mode == "patch":
        from patch60 import apply
        names = os.environ.get("PATCH_NAMES")
        print("hooks:", ",".join(apply(emu, names.split(",") if names else None)))
    h = Heap(emu)
    prev = h.snap().copy()
    n = np.zeros(prev.size, np.int32)
    s = np.zeros(prev.size, np.float64)
    for _ in range(frames):
        if mode.startswith("patch"):
            emu.write(flag, 0, 1)
        emu.step(None if keys == "-" else keys)
        cur = h.snap()
        ch = cur != prev
        n += ch
        pf, cf = prev.view(np.float32), cur.view(np.float32)
        with np.errstate(all="ignore"):
            d = np.abs(cf - pf).astype(np.float64)
        ok = ch & np.isfinite(d) & (d < 1e4) & (np.abs(pf) < 1e6) & (np.abs(pf) > 1e-6)
        s += np.where(ok, d, 0)
        prev = cur.copy()
    np.savez(out, n=n, s=s, pages=np.array(h.pages, np.uint32))


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    top = int(sys.argv[sys.argv.index("--top") + 1]) if "--top" in sys.argv else 60
    if "--top" in sys.argv:
        args.remove(str(top))
    state = args[0]
    frames = int(args[1]) if len(args) > 1 else 240
    keys = args[2] if len(args) > 2 else "-"
    res = {}
    for mode in ("orig", "patch"):
        out = os.path.join(ROOT, "out", "oras", f"rate_{mode}.npz")
        subprocess.run([sys.executable, __file__, "--child", state, mode, str(frames), keys, out],
                       stderr=subprocess.DEVNULL, check=True)
        res[mode] = np.load(out)
    pages = res["orig"]["pages"]
    assert (pages == res["patch"]["pages"]).all(), "heap layout differs"
    no, np_ = res["orig"]["n"], res["patch"]["n"]
    so, sp = res["orig"]["s"], res["patch"]["s"]

    def addr(i):
        return int(pages[i >> 10]) + (i & 0x3FF) * 4
    # float words: rate ratio by summed |delta|; others: by change count
    fl = (so > 0) & (sp > 0) & (no >= 8)
    rf = np.where(fl, sp / np.maximum(so, 1e-30), 0)
    ints = ~fl & (no >= 8) & (np_ > 0)
    ri = np.where(ints, np_ / np.maximum(no, 1), 0)
    for name, r, cnt in (("float |delta| ratio", rf, fl), ("change-count ratio", ri, ints)):
        fast = np.nonzero(cnt & (r > 1.6) & (r < 2.5))[0]
        slow = np.nonzero(cnt & (r > 0.3) & (r < 0.65))[0]
        same = int((cnt & (r > 0.85) & (r < 1.18)).sum())
        print(f"== {name}: {cnt.sum()} active words, ~1x {same}, ~2x {len(fast)}, ~0.5x {len(slow)}")
        groups = {}
        for i in fast:
            groups.setdefault(addr(i) >> 12, []).append(i)
        for pg, idx in sorted(groups.items(), key=lambda kv: -len(kv[1]))[:top]:
            ex = ", ".join(f"{addr(i):08X} {r[i]:.2f}" + (f" ({so[i]:.3g}/{no[i]})" if cnt is fl else f" ({no[i]})")
                           for i in idx[:4])
            print(f"  page {pg << 12:08X}: {len(idx)} words  e.g. {ex}")
        if len(slow):
            print("  ~0.5x e.g. " + ", ".join(f"{addr(i):08X} {r[i]:.2f}" for i in slow[:8]))


if __name__ == "__main__":
    if sys.argv[1] == "--child":
        child(sys.argv[2], sys.argv[3], int(sys.argv[4]), sys.argv[5], sys.argv[6])
    else:
        main()
