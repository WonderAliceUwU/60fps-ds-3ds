"""Period (in VBlanks) of a looping screen animation (cursor blink, idle menu anims), original vs patched.

    .venv/bin/python games3ds/ie123/notes/period.py <state> <frames> [--game 1|2] [--old] [--screen top|bot] [--force (gate held open)] [--game 0 (no game CRO words: hexagon menu)]

Hashes the screen every VBlank from the state with no input and reports the smallest p > 0 with
image[t] == image[t + p] for >= 95 % of t: equal periods = the animation runs at the original real-time speed.
"""
import hashlib, json, os, subprocess, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
args = [a for a in sys.argv[1:] if not a.startswith("--")]
opt = lambda k, d=None: sys.argv[sys.argv.index(k) + 1] if k in sys.argv else d  # noqa: E731
game, scr = opt("--game", "1"), opt("--screen", "bot")
for v in (game, scr):
    if v in args: args.remove(v)
st, n = args[0], int(args[1])

def masked(sc):
    """(top, bottom) without the swap-indicator pixel: the bottom screen's (359, 0) toggles on every buffer
    swap (GAME.md, first session), which makes a static screen look animated."""
    t, b = bytearray(sc[0]), bytearray(sc[1])
    pitch = len(b) // 240
    px = 4 if pitch >= 1600 else 2
    b[359 * px:360 * px] = bytes(px)
    return bytes(t), bytes(b)


if os.environ.get("PERIOD_CHILD"):
    import patch60 as P
    words = {}
    if os.environ["PERIOD_CHILD"] == "1":
        if game == "0":
            words = {a: v for a, v in P.patches().items() if not (P.M1[0] <= a < P.M1[1])}
        elif game == "2":
            import ie2_match
            words = ie2_match.bench_patches()
        else:
            words = P.patches()
    from ie import make_emu
    from ie import screens as _screens
    screens = lambda e: masked(_screens(e))
    emu = make_emu(st, new3ds="--old" not in sys.argv)
    for a, (o, w) in words.items():
        emu.write(a, w, 4)
    emu.write(P.FLAG, 0, 4)
    hs = []
    for _ in range(n):
        if os.environ["PERIOD_CHILD"] == "1" and "--force" in sys.argv:
            emu.write(P.FLAG, 2, 4)
        emu.step(None)
        hs.append(hashlib.md5(bytes(screens(emu)[scr == "bot"])).hexdigest())
    print(json.dumps(hs))
    sys.exit()
for p in ("0", "1"):
    out = subprocess.run([sys.executable] + sys.argv, env=dict(os.environ, PERIOD_CHILD=p), capture_output=True, text=True).stdout
    hs = json.loads(out.strip().splitlines()[-1])
    hs = hs[30:]   # skip the start
    per = None
    for q in range(1, len(hs) // 2):
        same = sum(hs[t] == hs[t + q] for t in range(len(hs) - q))
        if same >= 0.95 * (len(hs) - q):
            per = q
            break
    print(f"{'patched ' if p == '1' else 'original'}: {len(set(hs))} distinct images, new image on "
          f"{sum(hs[t] != hs[t - 1] for t in range(1, len(hs)))}/{len(hs) - 1} VBlanks, period {per}")
