"""Original vs patched: sample RAM words every frame from the same state and inputs.

    .venv/bin/python games3ds/ie123/notes/trace.py <state> <frames> <keys|-> <addr[:type]>... [--old]
        [--every N] [--p addr=word ...]  (default patch: ab.P60)

type: i32 (default), f32, u16, u8. Prints rows every N frames: original | patched.
Keys: "KEY" held all the time, or "KEY@a-b;KEY2@c-d" frame ranges (1-based, inclusive).
"""
import os, subprocess, sys, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ab import P60  # noqa: E402
T = {"i32": "s32", "f32": "f32", "u16": "u16", "u8": "u8", "u32": "u32"}


def keys_at(spec, f):
    if spec == "-":
        return None
    if "@" not in spec:
        return spec
    for part in spec.split(";"):
        k, r = part.split("@"); a, b = r.split("-")
        if int(a) <= f <= int(b):
            return k
    return None


def child(st, n, spec, addrs, old, patch):
    from ie import make_emu
    emu = make_emu(st, new3ds=not old)
    for a, w in patch.items():
        emu.write(a, w, 4)
    rows = []
    for f in range(1, n + 1):
        emu.step(keys_at(spec, f))
        row = []
        for a, t in addrs:
            try:
                row.append(emu.read(a, T[t]))
            except Exception:
                row.append(None)
        rows.append(row)
    print(json.dumps(rows))


if __name__ == "__main__":
    a = sys.argv[1:]
    if a[0] == "--child":
        addrs = [(int(x.split(":")[0], 0), x.split(":")[1]) for x in a[4].split(",")]
        patch = {int(x.split("=")[0], 0): int(x.split("=")[1], 0) for x in a[6:]}
        child(a[1], int(a[2]), a[3], addrs, a[5] == "1", patch); sys.exit()
    opt = lambda k, d: a[a.index(k) + 1] if k in a else d
    st, n, spec = a[0], int(a[1]), a[2]
    rest = a[3:a.index("--p")] if "--p" in a else a[3:]
    addrs = [x if ":" in x else x + ":i32" for x in rest if x.startswith("0x")]
    every, old = int(opt("--every", "10")), "--old" in a
    ps = a[a.index("--p") + 1:] if "--p" in a else [f"{k:#x}={v:#x}" for k, v in P60.items()]
    res = []
    for patch in ([], ps):
        r = subprocess.run([sys.executable, __file__, "--child", st, str(n), spec, ",".join(addrs),
                            "1" if old else "0"] + patch, capture_output=True, text=True)
        res.append(json.loads(r.stdout.strip().splitlines()[-1]))
    fmt = lambda v: "-" if v is None else (f"{v:.3f}" if isinstance(v, float) else str(v))
    print("frame | " + " ".join(addrs) + " | patched")
    for f in range(every, n + 1, every):
        o, p = res[0][f - 1], res[1][f - 1]
        print(f"{f:5d} | " + " ".join(fmt(v) for v in o) + " | " + " ".join(fmt(v) for v in p))
