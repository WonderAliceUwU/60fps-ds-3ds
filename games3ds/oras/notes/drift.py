"""Drift map, battle_turn style: drift.py child orig|patch <state> <frames>  (writes out/oras/evt_<mode>.npz), then drift.py cmp: words first changing in orig VBlank 4-56 with few changes, orig vs patch first-change VBlank. Edit the cmp filter for other windows."""
import os, sys
import numpy as np
ROOT = __import__("os").path.abspath(__file__ + "/../../../..")
sys.path[:0] = [ROOT + "/games3ds/tools", ROOT + "/games3ds/oras/notes"]
D = ROOT + "/out/oras/"
if sys.argv[1] == "child":
    from emu3ds import Emu3DS
    from heap import Heap
    mode, st, n = sys.argv[2], sys.argv[3], int(sys.argv[4])
    emu = Emu3DS(ROOT + "/roms/Pokemon Omega Ruby.3ds")
    emu.run(1); emu.load_state(st)
    if mode == "patch":
        from patch60 import apply; apply(emu)
    h = Heap(emu)
    prev = h.snap().copy()
    first = np.zeros(prev.size, np.int32); cnt = np.zeros(prev.size, np.int32); last = np.zeros(prev.size, np.int32)
    for f in range(1, n + 1):
        if mode != "orig": emu.write(0x08C650C1, 0, 1)
        emu.step(None)
        cur = h.snap(); ch = cur != prev
        first[ch & (first == 0)] = f; last[ch] = f; cnt += ch
        prev = cur.copy()
    np.savez(D + f"evt_{mode}.npz", first=first, last=last, cnt=cnt, pages=np.array(h.pages, np.uint32), final=prev)
else:
    o, p = np.load(D + "evt_orig.npz"), np.load(D + "evt_patch.npz")
    assert (o["pages"] == p["pages"]).all()
    pages = o["pages"]
    addr = lambda i: int(pages[i >> 10]) + (i & 0x3FF) * 4
    fo, fp, co, cp = o["first"], p["first"], o["cnt"], p["cnt"]
    sel = np.nonzero((fo >= 4) & (fo <= 56) & (fp > 0) & (co <= 4) & (cp <= 6))[0]
    rows = sorted(sel, key=lambda i: fo[i])
    for i in rows:
        print(f"{addr(i):08X} orig first {fo[i]:3d} n{co[i]}  patch first {fp[i]:3d} n{cp[i]}  ratio {fp[i]/fo[i]:.2f}  final o {o['final'][i]:x} p {p['final'][i]:x}")
