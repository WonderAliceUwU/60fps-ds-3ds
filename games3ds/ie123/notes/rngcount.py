"""Count gameplay RNG rolls (0xB6BCAC) per caller over N VBlanks, original or with patch60 (--patch), from a
state, tapping the left command button every 90 VBlanks. Bench only: the LR logger cave goes in POOL.

    .venv/bin/python games3ds/ie123/notes/rngcount.py <state> <frames> [--patch] [--func addr (count calls of another function, first word not pc-relative)]
"""
import sys, os
from collections import Counter
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import hook
import patch60 as P
from ie import make_emu
st, n = sys.argv[1], int(sys.argv[2])
e = make_emu(st)
if "--patch" in sys.argv:
    P.apply(e)
hook.PAD = P.POOL
FUNC = int(sys.argv[sys.argv.index("--func") + 1], 0) if "--func" in sys.argv else 0xB6BCB0
drain = hook.callers(e, FUNC, reg="r0")
c = Counter()
for f in range(n):
    e.touch = (50, 220) if f % 90 < 6 else None
    e.step(None)
    c.update(drain())
print(sum(c.values()), "rolls:", " ".join(f"{lr:#x}/{r:#x}x{k}" for (lr, r), k in c.most_common(14)))
