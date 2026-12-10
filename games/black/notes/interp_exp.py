"""Python-side interpolation experiment (needs the draw-every-frame cave in codes.txt).
On the logic frame, before the extra draw: in-use map objects get pos = (prev + cur) / 2; restored after.
python interp_exp.py <state> <frames> <KEY|-> [--shots dir] [--off]"""
import os, sys, hashlib
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "../../../tools"))
from ds import Emu
from codes import read_codes
a = sys.argv[1:]
shots = a[a.index("--shots") + 1] if "--shots" in a else None
off = "--off" in a
emu = Emu("roms/Pokemon Black.nds"); emu.load_state(a[0])
emu.set_codes(read_codes(os.path.join(os.path.dirname(__file__), "../codes.txt")))
n = int(a[1]); key = a[2]
FM = [0]
emu.on_exec(0x02188B58, lambda e: FM.__setitem__(0, e.regs()["r1"]))
prev = {}; saved = {}
def sg(v): return v - (1 << 32) if v >= 1 << 31 else v
def mmdls(e):
    sysp = e.read(FM[0] + 0x38); buf = e.read(sysp + 0x18); mx = e.read(sysp + 4, "u16")
    for i in range(mx):
        m = buf + i * 0x100
        if e.read(m) & 1:
            yield m
CAM = [int(x, 16) for x in os.environ.get("CAMVEC", "").split(",") if x]
def objs(e):
    for m in mmdls(e):
        yield m + 0x44
    for c in CAM:
        yield c
def before(e):
    if off: return
    saved.clear()
    for m in objs(e):
        cur = [e.read(m + 4 * k, "s32") for k in range(3)]
        saved[m] = cur
        p = prev.get(m)
        if p and all(abs(c - q) < 0x20000 for c, q in zip(cur, p)):
            for k in range(3):
                e.write(m + 4 * k, (cur[k] + p[k]) // 2)
def after(e):
    for m, cur in saved.items():
        for k in range(3):
            e.write(m + 4 * k, cur[k])
        prev[m] = cur
emu.on_exec(0x023DF020, before)
emu.on_exec(0x023DF030, after)
s = ""; last = None
for f in range(n):
    emu.step([key] if key != "-" else [])
    img = emu.e.screenshot().crop((0, 0, 256, 192))
    h = hashlib.md5(img.tobytes()).hexdigest(); s += "." if h == last else "#"; last = h
    if shots:
        os.makedirs(shots, exist_ok=True); img.save(f"{shots}/{f:03d}.png")
print(s)
