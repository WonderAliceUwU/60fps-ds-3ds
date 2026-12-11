"""Original vs patched RAM at the same VBlanks: which words differ (things that run per frame
instead of per logic update, or interpolation leftovers).

    IE_MATCH60=1 .venv/bin/python games3ds/ie123/notes/ramcmp.py <state> <frames> [lo hi] [--touch x,y@a-b]
"""
import os, sys, json, subprocess
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
a = [x for x in sys.argv[1:] if not x.startswith("--")]
_r = a[4:6] if a[0] == "child" else a[2:4]
RANGES = [(int(_r[0], 0), int(_r[1], 0))] if len(_r) == 2 else [(0x08600000, 0x08660000)]
TMP = "/private/tmp/ramcmp"


def child(st, n, patched):
    from ie import make_emu
    e = make_emu(st)
    if patched:
        from patch60 import apply; apply(e)
    for f in range(n):
        e.step(None)
    buf = b"".join(e.read_bytes(lo, hi - lo) for lo, hi in RANGES)
    open(f"{TMP}_{int(patched)}.bin", "wb").write(buf)


if __name__ == "__main__":
    if a[0] == "child":
        child(a[1], int(a[2]), a[3] == "1"); sys.exit()
    st, n = a[0], int(a[1])
    for p in (0, 1):
        subprocess.run([sys.executable, __file__, "child", st, str(n), str(p)] + a[2:4], check=True)
    o = np.frombuffer(open(f"{TMP}_0.bin", "rb").read(), np.uint32)
    p = np.frombuffer(open(f"{TMP}_1.bin", "rb").read(), np.uint32)
    idx = np.nonzero(o != p)[0]
    base = RANGES[0][0]
    print(f"{len(idx)} words differ")
    for i in idx[:int(os.environ.get("N", "80"))]:
        print(f"{base + 4 * i:08X} {o[i]:08X} {p[i]:08X}")
