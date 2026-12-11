"""Trace values orig (30 Hz) vs 60 Hz forced + patch60 from the same state, and summarize each
value's change events: tracecmp.py <state> <frames> <addr[:type]>... [--keys K] [--dump]
Prints per value: number of changes, VBlanks between changes, and the first values."""
import os
import subprocess
import sys
import json

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
HERE = os.path.dirname(os.path.abspath(__file__))


def child(state, mode, n, specs, keys):
    sys.path[:0] = [os.path.join(ROOT, "games3ds", "tools"), HERE]
    from emu3ds import Emu3DS
    emu = Emu3DS(os.path.join(ROOT, "roms", "Pokemon Omega Ruby.3ds"))
    emu.run(1)
    emu.load_state(state)
    if mode == "patch":
        from patch60 import apply
        names = os.environ.get("PATCH_NAMES")
        apply(emu, names.split(",") if names else None)
    rows = []
    for _ in range(n):
        if mode != "orig":
            emu.write(0x08C650C1, 0, 1)
        emu.step(None if keys == "-" else keys)
        rows.append([emu.read(a, t) for a, t in specs])
    print("JSON" + json.dumps(rows))


def main():
    a = sys.argv[1:]
    keys = "-"
    if "--keys" in a:
        i = a.index("--keys"); keys = a[i + 1]; del a[i:i + 2]
    dump = "--dump" in a
    a = [x for x in a if x != "--dump"]
    state, n, specs = a[0], int(a[1]), a[2:]
    res = {}
    modes = os.environ.get("MODES", "orig,patch").split(",")
    procs = {m: subprocess.Popen([sys.executable, __file__, "--child", state, m, str(n), keys] + specs,
                                 stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True) for m in modes}
    for m, p in procs.items():
        out = p.communicate()[0]
        res[m] = json.loads([l for l in out.splitlines() if l.startswith("JSON")][0][4:])
    for j, s in enumerate(specs):
        print(s)
        for m in modes:
            col = [r[j] for r in res[m]]
            ev = [i for i in range(1, n) if col[i] != col[i - 1]]
            gaps = [b - a for a, b in zip(ev, ev[1:])]
            fmt = (lambda v: f"{v:.4g}") if isinstance(v := col[0], float) else (lambda v: f"{v:x}")
            print(f"  {m:6} changes {len(ev):4}  first {ev[:6]}  gaps {gaps[:16]}")
            spans, cur = [], None
            for e in ev:
                if cur and e - cur[1] <= 4:
                    cur[1] = e
                else:
                    cur = [e, e]; spans.append(cur)
            if isinstance(col[0], float) or True:
                print("    spans", " ".join(f"{a}+{b - a + 1}" for a, b in spans[:20]))
            if dump:
                print("    ", " ".join(fmt(v) for v in col[:200]))


if __name__ == "__main__":
    if sys.argv[1] == "--child":
        st, m, n, keys = sys.argv[2], sys.argv[3], int(sys.argv[4]), sys.argv[5]
        specs = [(int(x.split(":")[0], 16), (x.split(":") + ["f32"])[1]) for x in sys.argv[6:]]
        child(st, m, n, specs, keys)
    else:
        main()
