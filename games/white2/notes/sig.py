"""Find Black functions in White 2 by masked byte signatures (static, no emulator).
python sig.py <black_addr_hex>[:len] ...   prints best White 2 matches (file, RAM address, score)
Thumb: BL/BLX halfwords are ignored; ARM: words with a pc-relative/branch look are ignored."""
import os, sys
import numpy as np
R = os.path.abspath(__file__ + "/../../../..")
def load(g):
    m = []
    for l in open(os.path.join(R, "out", g, "map.txt")):
        p = l.split()
        if len(p) >= 2 and p[0].endswith(".bin"):
            m.append((p[0], int(p[1], 16), open(os.path.join(R, "out", g, p[0]), "rb").read()))
    return m
B, W = load("black"), load("white2")
def black_bytes(a, n, ov=None):
    for name, base, d in B:
        if base <= a < base + len(d) and (ov is None or name.startswith(ov)):
            return name, d[a - base:a - base + n]
for arg in sys.argv[1:]:
    a, _, n = arg.partition(":"); a = int(a, 16) & ~1; n = int(n or "64", 16 if n.startswith("0x") else 10)
    ov = None
    if "@" in arg: pass
    name, sig = black_bytes(a, n, "ov021" if 0x02187000 <= a < 0x021E0000 else None)
    h = np.frombuffer(sig[:len(sig)//2*2], "<u2")
    mask = ~(((h >> 11) >= 0x1D))          # drop BL/BLX halves (0xE800+)
    best = []
    for wn, base, d in W:
        if len(d) < len(sig): continue
        arr = np.frombuffer(d[:len(d)//2*2], "<u2")
        L = len(h)
        if len(arr) < L: continue
        win = np.lib.stride_tricks.sliding_window_view(arr, L)
        sc = ((win == h) | ~mask).sum(axis=1) - (~mask).sum()
        i = int(sc.argmax()); best.append((int(sc[i]), wn, base + 2*i))
    best.sort(reverse=True)
    tot = int(mask.sum())
    print(f"{a:08X} ({name}, {tot} hw):", "  ".join(f"{w}@{ad:08X} {s}/{tot}" for s, w, ad in best[:3]))
