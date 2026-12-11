"""Find animation players whose frame goes backwards (not a loop wrap) with the patch: stutter.
animjump.py state frames 'sched'. Hooks the anim player 0x020714F8 (r0 = player struct p,
frame = [[p+0x10]], speed [p+0x18])."""
import sys
sys.path.insert(0, "tools")
from ds import Emu
from codes import read_codes
e = Emu("roms/Spider-Man Friend or Foe.nds")
st, n = sys.argv[1], int(sys.argv[2]); sched = eval(sys.argv[3]) if len(sys.argv) > 3 else []
for lab in ("orig", "patch"):
    e.load_state(st); e.set_codes(read_codes("games/fof/codes.txt") if lab == "patch" else [])
    ps = set(); e.on_exec(0x020714F8, lambda em: ps.add(em.regs()["r0"]))
    hist = {}
    for f in range(n):
        e.step([x for s, d, k in sched if s <= f < s + d for x in k.split("+")])
        for p in ps:
            q = e.read(p + 0x10)
            if 0x02000000 <= q < 0x02400000:
                hist.setdefault(p, []).append((f, e.read(q, "s32"), e.read(p + 0x18, "s32")))
    e.on_exec(0x020714F8, None)
    bad = {}
    for p, h in hist.items():
        for (f0, a, _), (f1, b, s) in zip(h, h[1:]):
            if b < a and b > 0x1000 and s > 0:   # went back, not to the start: not a loop restart
                bad.setdefault(p, []).append((f1, a >> 12, b >> 12))
    print(lab, len(hist), "players;", {hex(p): v[:6] for p, v in list(bad.items())[:8]})
    # holds: speed > 0, frame unchanged for a frame, then a jump bigger than one 60 Hz step
    for p, h in hist.items():
        ev = [(f1, (b - a) >> 8) for (f0, a, _), (f1, b, s) in zip(h, h[1:]) if s > 0]
        d = [x for _, x in ev]
        holds = sum(1 for x, y in zip(d, d[1:]) if x == 0 and y > 0)
        if holds > 5: print("  ", lab, hex(p), "holds", holds, "deltas(1/256 frame)", d[:60])
