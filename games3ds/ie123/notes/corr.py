"""Find RAM words (f32 or s32) that follow a given fx32 value linearly over a few updates (e.g. the
render copy of the ball position).

    .venv/bin/python games3ds/ie123/notes/corr.py <state> <addr> [updates] [--patch]

Scans the heap 0x08000000-0x08800000 and the linear heap 0x14000000-0x18000000 in 64 KB chunks.
"""
import os, sys
import numpy as np, warnings
warnings.filterwarnings("ignore")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ie import make_emu  # noqa: E402

a = [x for x in sys.argv[1:] if not x.startswith("--")]
st, addr = a[0], int(a[1], 0)
n = int(a[2]) if len(a) > 2 else 6
emu = make_emu(st)
if "--patch" in sys.argv:
    from patch60 import apply; apply(emu)
TOL = float(sys.argv[sys.argv.index("--tol") + 1]) if "--tol" in sys.argv else 1e-3
RANGES = [(0x08000000, 0x10000000), (0x14000000, 0x1C000000)]
chunks = []
for lo, hi in RANGES:
    for c in range(lo, hi, 0x1000):
        try:
            emu.read_bytes(c, 4); chunks.append(c)
        except Exception:
            pass
def snap():
    return np.concatenate([np.frombuffer(emu.read_bytes(c, 0x1000), np.uint8) for c in chunks])
vals, snaps = [], []
for i in range(n + 1):
    vals.append(emu.read(addr, "s32")); snaps.append(snap())
    emu.step(None); emu.step(None)
v = np.array(vals, float); dv = np.diff(v)
S = np.stack(snaps)
for name, typ in (("f32", np.float32), ("s32", np.int32)):
    x = S.view(typ).astype(np.float64)
    dx = np.diff(x, axis=0)
    with np.errstate(all="ignore"):
        r = dx / dv[:, None]
    sel = dv != 0
    r, dxs = r[sel], dx[sel]
    ok = np.all(np.isfinite(r), 0) & np.all(dxs != 0, 0) & np.all(dx[~sel] == 0, 0)
    ref = np.median(r, 0)
    ok &= np.all(np.abs(r - ref) <= TOL * np.abs(ref) + 1e-9, 0)
    r = ref[None, :]
    if name == "f32":
        ok &= np.all((np.abs(x) > 1e-3) & (np.abs(x) < 1e6), 0)
    else:
        ok &= np.abs(r[0]) > 1e-3
    for j in np.nonzero(ok)[0][:40]:
        off = j * 4
        ch = chunks[off // 0x1000] + off % 0x1000
        print(f"{name} {ch:08X} ratio {r[0, j]:.6g} value {x[0, j]:.6g}")
