"""LR logger (hook.callers) on a function from a state, with the cave assembled BEFORE the emulator starts
(hook.assemble forks; forking with the core loaded takes minutes).

    .venv/bin/python games3ds/ie123/notes/lrlog.py <state> <func> <frames> "<KEYS*n,...>" [reg] [--old] [--patch] [--force]

Env W="0xADDR=0xWORD,..." writes extra words first. `reg` may be a sequence ("r1; ldr r1, [sp, #16]") ending in r1.
In ina_main2 set CRO=2 (hook.word_at reads the right CRO).
"""
import os, sys
from collections import Counter
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import hook  # noqa: E402
if os.environ.get("PAD"):   # cave elsewhere (the mod uses hook.PAD), e.g. PAD=0x42FC00 in the bss tail
    hook.PAD = int(os.environ["PAD"], 0)


class Rec:
    def __init__(self): self.w = {}
    def write(self, a, v, n=4): self.w[a] = v
    def read(self, a, t="u32"): return 0


args = [a for a in sys.argv[1:] if not a.startswith("--")]
st, func, n, script = args[0], int(args[1], 0), int(args[2]), args[3]
reg = args[4] if len(args) > 4 else None
rec = Rec()
hook.callers(rec, func, reg=reg)
words = {}
if "--patch" in sys.argv:
    import patch60 as P
    words = P.patches()
from ie import make_emu  # noqa: E402
emu = make_emu(st, new3ds="--old" not in sys.argv)
for a, (o, w) in words.items():
    emu.write(a, w, 4)
for kv in filter(None, os.environ.get("W", "").split(",")):
    a_, v_ = (int(x, 0) for x in kv.split("=")); emu.write(a_, v_, 4)
for a, v in rec.w.items():
    emu.write(a, v, 4)
seq = []
for step in script.split(","):
    k, m = step.rsplit("*", 1)
    seq += [None if k == "-" else k] * int(m)
last = [0]


def drain():
    idx = emu.read(hook.BUF); out = []
    while last[0] != idx:
        last[0] = (last[0] + 1) & 63
        v = emu.read(hook.BUF + 4 + 4 * last[0])
        out.append((v, emu.read(hook.BUF + 0x104 + 4 * last[0])) if reg else v)
    return out


c = Counter()
FORCE = "--force" in sys.argv               # gate forced open: FLAG = 2 before every frame (needs --patch)
for f in range(n):
    if FORCE:
        emu.write(P.FLAG, 2, 4)
    emu.step(seq[f] if f < len(seq) else None)
    c.update(drain())
for lr, k in c.most_common(25):
    print(f"lr {lr[0]:#x} {reg}={lr[1]:#x} x{k}" if reg else f"lr {lr:#x} x{k}")
