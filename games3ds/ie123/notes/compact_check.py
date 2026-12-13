"""Check that compact.py rewrites change nothing: run a state with and without the compacted functions and
compare RAM (match/heap ranges) and both screens every frame.

    .venv/bin/python games3ds/ie123/notes/compact_check.py <state> <frames> [all|lo,lo,...] [--old] [--tap]
"""
import hashlib, json, os, subprocess, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
RANGES = [(0x8600000, 0x59000), (0x14000000 + 0x9C0000, 0x40000), (0x2B39A8, 0x7C000)]


def words(sel):
    import compact as C
    out = {}
    fs = [f for f in C.funcs() if f < C.THI] + [C.THI]
    want = None if sel == "all" else {int(x, 16) for x in sel.split(",")}
    for lo, hi in zip(fs, fs[1:]):
        if want is not None and lo not in want:
            continue
        try:
            ch, free = C.compact(lo, hi)
        except Exception:
            continue
        if free:
            out.update(ch)
    return out


def child(st, n, sel, on, old, tap):
    from ie import make_emu, screens
    e = make_emu(st, new3ds=not old)
    if on:
        w = words(sel)
        for a, (o, nw) in w.items():
            assert e.read(a) == o, hex(a)
            e.write(a, nw, 4)
    rows = []
    for f in range(n):
        e.touch = (50, 220) if tap and f % 90 < 6 else None
        e.step(None)
        h = hashlib.md5()
        for a, l in RANGES:
            h.update(e.read_bytes(a, l))
        for s in screens(e):
            h.update(s)
        rows.append(h.hexdigest()[:8])
    print(json.dumps(rows))


if __name__ == "__main__":
    a = sys.argv[1:]
    if a[0] == "--child":
        child(a[1], int(a[2]), a[3], a[4] == "1", a[5] == "1", a[6] == "1"); sys.exit()
    st, n, sel = a[0], int(a[1]), (a[2] if len(a) > 2 and not a[2].startswith("--") else "all")
    old, tap = "--old" in a, "--tap" in a
    res = []
    for on in (0, 1):
        r = subprocess.run([sys.executable, __file__, "--child", st, str(n), sel, str(on), str(int(old)), str(int(tap))],
                           capture_output=True, text=True)
        if r.returncode:
            print(r.stderr[-2000:]); sys.exit(1)
        res.append(json.loads(r.stdout.strip().splitlines()[-1]))
    d = [f + 1 for f in range(n) if res[0][f] != res[1][f]]
    print(f"{st}: {n} frames, {len(words(sel))} words changed, {len(d)} frames differ" + (f", first {d[:5]}" if d else ""))
