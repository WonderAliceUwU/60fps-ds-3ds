"""IE1 match phases (duels etc.): original vs patched timeline at the same VBlanks, with the same input.

    .venv/bin/python games3ds/ie123/notes/duelab.py <state> <frames> ["<matchab script>"] [--proc 0xADDR] [--shots]

Records per VBlank the match process state [proc+0xC] / sub [proc+0xD] and whether each screen changed,
then prints, for each build, the phases (state, sub, first..last VBlank, new images top/bottom). Same
behaviour per real second = the same phases start at the same VBlanks (within 1) in both builds.
The process object (0xB84FCC's r0) is 0x15647F58 in duel1.st/duel2.st/zeus states; pass --proc otherwise.
EXTRA=addr[:type],... adds columns printed at each phase start.
"""
import json, os, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from matchab import parse, inputs  # noqa: E402


def child(st, n, script, patched, proc):
    from ie import make_emu, screens
    e = make_emu(st)
    if patched:
        if os.environ.get("IE_GAME") == "2":   # IE2: IE_GAME=2 IE_SAVEDIR=save_ie2_1212 --proc 0x15656858
            from ie2_match import apply
        else:
            from patch60 import apply
        apply(e)
    ev = parse(script)
    pt, pb = screens(e)
    rows = []
    extra = [x.partition(":") for x in filter(None, os.environ.get("EXTRA", "").split(","))]
    for f in range(1, n + 1):
        keys, touch = inputs(ev, f)
        e.touch = touch
        e.step(keys)
        t, b = screens(e)
        rows.append([e.read(proc + 0xC) & 0xFF, e.read(proc + 0xD) & 0xFF, int(t != pt), int(b != pb)]
                    + [e.read(int(a, 0), ty or "s32") for a, _, ty in extra])
        pt, pb = t, b
    print(json.dumps(rows))


def phases(rows):
    out, s = [], 0
    for i in range(1, len(rows) + 1):
        if i == len(rows) or rows[i][:2] != rows[s][:2]:
            seg = rows[s:i]
            out.append((rows[s][0], rows[s][1], s + 1, i, sum(r[2] for r in seg), sum(r[3] for r in seg), rows[s][4:]))
            s = i
    return out


if __name__ == "__main__":
    a = sys.argv[1:]
    if a[0] == "--child":
        child(a[1], int(a[2]), a[3], a[4] == "1", int(a[5], 0))
        sys.exit()
    proc = a[a.index("--proc") + 1] if "--proc" in a else "0x15647F58"
    pos = [x for i, x in enumerate(a) if not x.startswith("--") and a[i - 1] != "--proc"]
    st, n, script = pos[0], int(pos[1]), (pos[2] if len(pos) > 2 else "")
    procs = [subprocess.Popen([sys.executable, __file__, "--child", st, str(n), script, str(p), proc],
                              stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True) for p in (0, 1)]
    res = [phases(json.loads(p.communicate()[0].strip().splitlines()[-1])) for p in procs]
    for name, ph in zip(("original", "patched"), res):
        print(name)
        for s, sub, f0, f1, ct, cb, ex in ph:
            print(f"  st {s:3d}/{sub:3d}  {f0:5d}-{f1:5d} ({f1 - f0 + 1:4d})  new top {ct:4d} bottom {cb:4d}  {ex if ex else ''}")
