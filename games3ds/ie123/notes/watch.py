"""Who writes an address? Debug core watchpoint from a state.

    .venv/bin/python games3ds/ie123/notes/watch.py <state> <addr> <size> <skip> <frames> [reads]

Env FORCE=addr:value writes a word before every VBlank (skip and watch).
"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from collections import Counter
from ie import make_emu  # noqa: E402
st, addr, size, skip, n = sys.argv[1], int(sys.argv[2], 0), int(sys.argv[3]), int(sys.argv[4]), int(sys.argv[5])
emu = make_emu(st, debug=True, new3ds=os.environ.get('OLD3DS') is None)
FA = [int(x, 0) for x in os.environ['FORCE'].split(':')] if os.environ.get('FORCE') else None
for f in range(1, skip + 1):  # same touch pattern as autoplay/pace/diff12
    emu.touch = (50, 220) if f % 90 < 6 else None
    if FA: emu.write(FA[0], FA[1], 4)
    emu.step(None)
emu.touch = None
c = Counter(); first = {}
hits = []
for _ in range(n):
    if FA: emu.write(FA[0], FA[1], 4)
    hits += emu.watch(addr, size, frames=1, reads=len(sys.argv) > 6)
for kind, sz, val, va, pc, lr in hits:
    k = (kind, va, pc, lr); c[k] += 1; first.setdefault(k, val)
for (kind, va, pc, lr), m in c.most_common(30):
    print(f"{kind} {va:#x} pc {pc:#x} lr {lr:#x} x{m} val {first[(kind, va, pc, lr)]:#x}")
