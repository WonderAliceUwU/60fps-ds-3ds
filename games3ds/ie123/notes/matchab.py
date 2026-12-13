"""IE1 match: original vs patched (IE_MATCH60 caves) logic state at the same VBlanks, with touch/key input.

    IE_MATCH60=1 .venv/bin/python games3ds/ie123/notes/matchab.py <state> <frames> "<script>"

script: ";"-separated "a-b:touch:X:Y[:X2:Y2]" (touch from X,Y moving linearly to X2,Y2 over frames a..b,
1-based, bottom-screen pixels 320x240) or "a-b:KEYS". Compares, at every frame where both builds ran the
logic (the original's update frames), the match counters, ball, 22 players (x, y, speed, state) and the
camera; prints the first frames that differ and a summary.
"""
import os, sys, json, subprocess
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

MGR = 0x0862210C


def parse(script):
    ev = []
    for part in filter(None, script.split(";")):
        rng, what = part.split(":", 1)
        a, b = map(int, rng.split("-"))
        ev.append((a, b, what))
    return ev


def inputs(ev, f):
    keys, touch = None, None
    for a, b, what in ev:
        if a <= f <= b:
            if what.startswith("touch:"):
                c = list(map(float, what.split(":")[1:]))
                if len(c) == 2:
                    c += c
                t = (f - a) / max(1, b - a)
                touch = (int(c[0] + (c[2] - c[0]) * t), int(c[1] + (c[3] - c[1]) * t))
            else:
                keys = what
    return keys, touch


def child(st, n, script, patched):
    from ie import make_emu
    e = make_emu(st)
    ie2 = os.environ.get("IE_GAME") == "2"    # IE2 (ina_main2): IE_GAME=2 IE_SAVEDIR=save_ie2_1212
    if patched:
        if ie2:
            from ie2_match import apply
        else:
            from patch60 import apply
        apply(e)
    ev = parse(script)
    if ie2:
        return child2(e, n, ev)
    t = e.read(MGR + 0xB40)
    ps = [e.read(t + 8 + 4 * i) for i in range(22)]
    rows = []
    for f in range(1, n + 1):
        keys, touch = inputs(ev, f)
        e.touch = touch
        e.step(keys)
        row = [e.read(0x8622C60), e.read(0x8622D28), e.read(0x8639EE0), e.read(0x8609BA8), e.read(0x8609BAC)]
        row += [e.read(0x863AD60 + o, "s32") for o in (0, 4, 8)]
        for p in ps:
            row += [e.read(p + 0xC0, "s32"), e.read(p + 0xC4, "s32"), e.read(p + 0xF8, "s32"), e.read(p + 0xFC, "u16")]
        for x in filter(None, os.environ.get("EXTRA", "").split(",")):   # EXTRA=addr[:s16|u16|s32],...
            ad, _, ty = x.partition(":")
            row.append(e.read(int(ad, 0), ty or "s32"))
        if patched:   # camera / ring may show a midpoint right after a 60 fps update: compare true values
            from patch60 import SAVE, S_CAM
            if e.read(SAVE):
                row[3], row[4] = e.read(SAVE + S_CAM), e.read(SAVE + S_CAM + 4)
        rows.append(row)
    print(json.dumps(rows))


def child2(e, n, ev):
    """IE2: same columns. Clock 0x8593A88, think counter mgr+0xB94, ring index mgr+0xC5C (unverified), no camera,
    ball not found yet (by = [[mgr+0xB7C]+0x44], unverified), players from [mgr+0xB80]: x/y [[p+0xE8]+0/+4]
    ([p+0xE8] = 0x20-byte entries, +0xC anim timer, +0x10 anim frame shown as "st"), no speed column. Empty slots (mini-matches) read 0."""
    M2 = 0x0857FAF8
    t = e.read(M2 + 0xB80)
    ps = [e.read(t + 8 + 4 * i) for i in range(22)]
    rows = []
    for f in range(1, n + 1):
        keys, touch = inputs(ev, f)
        e.touch = touch
        e.step(keys)
        bc = e.read(M2 + 0xB7C)
        row = [e.read(M2 + 0xB94), e.read(M2 + 0xC5C), e.read(0x8593A88), 0, 0, 0, e.read(bc + 0x44, "s32") if bc else 0, 0]
        for p in ps:
            if p:
                s = e.read(p + 0xE8)
                row += [e.read(s, "s32"), e.read(s + 4, "s32"), 0, e.read(s + 0x10, "u16")]
            else:
                row += [0, 0, 0, 0]
        for x in filter(None, os.environ.get("EXTRA", "").split(",")):
            ad, _, ty = x.partition(":")
            row.append(e.read(int(ad, 0), ty or "s32"))
        rows.append(row)
    print(json.dumps(rows))


if __name__ == "__main__":
    a = sys.argv[1:]
    if a[0] == "--child":
        child(a[1], int(a[2]), a[3], a[4] == "1"); sys.exit()
    st, n, script = a[0], int(a[1]), a[2] if len(a) > 2 else ""
    res = []
    for p in (0, 1):
        r = subprocess.run([sys.executable, __file__, "--child", st, str(n), script, str(p)],
                           capture_output=True, text=True)
        res.append(json.loads(r.stdout.strip().splitlines()[-1]))
    o, p = res
    upd = [f for f in range(1, n) if o[f] != o[f - 1]]    # frames where the original changed
    bad = [f for f in range(n) if o[f] != p[f] and (f + 1 < n and o[f] != o[f + 1] or True)]
    # compare on frames right after an original update (logic state settled in both builds)
    diff = [f for f in range(n) if o[f] != p[f]]
    names = ["clk", "d28", "9ee0", "camx", "camy", "bx", "by", "bh"] + [f"p{i}.{k}" for i in range(22) for k in ("x", "y", "v", "st")]
    print(f"{n} frames, {len(diff)} differ")
    show = os.environ.get("SHOW")
    if show:
        i = names.index(show)
        for f in range(n):
            print(f"{f + 1:4d} {o[f][i]:>9} {p[f][i]:>9}{'  <>' if o[f][i] != p[f][i] else ''}")
    for f in diff[:8]:
        cols = [f"{names[i]} {o[f][i]}/{p[f][i]}" for i in range(len(names)) if o[f][i] != p[f][i]]
        print(f"  frame {f + 1}: " + ", ".join(cols[:8]))
