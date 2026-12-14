"""Menu / dialog timing, original vs patched: when does each distinct image first appear?

    .venv/bin/python games3ds/ie123/notes/menucmp.py <state> "<KEYS*n,touch:X:Y*n,...>" [--game 0|1|2] [--force] [--old] [--tag t]

Runs the key script twice from the state: original, then with the patch (patch60 for IE1, ie2_match for IE2;
--force also holds the gate open every VBlank, FLAG = 2, to see how a scene paces at 60 before it has its
own FLAG setter). Each screen's images are hashed; for every image seen in both runs it prints the VBlank of
its first appearance in each (top/bottom), so a scene that runs at the original speed shows equal columns
(+-1 for input read one VBlank earlier) and a 2x scene shows the patched column at half. Also prints new
images per 60 VBlanks. Patch words are computed BEFORE the emulator starts (hook.assemble forks a process,
and forking with the core loaded takes minutes).
"""
import hashlib, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import patch60 as P  # noqa: E402

args = [a for a in sys.argv[1:] if not a.startswith("--")]
opt = lambda k, d=None: sys.argv[sys.argv.index(k) + 1] if k in sys.argv else d  # noqa: E731
game = opt("--game", "1")
for k in ("--game", "--tag"):
    if k in sys.argv: args.remove(opt(k))
st, script = args[0], args[1]
if game == "0":     # no game CRO mapped (hexagon menu, boot): code.bin words only
    words = {a: v for a, v in P.patches().items() if not (P.M1[0] <= a < P.M1[1])}
elif game == "2":
    import ie2_match
    words = ie2_match.bench_patches()
else:
    words = P.patches()
# EXTRA="0xADDR=0xWORD,..." adds bench words to the patched run (tries before they go into a patch module)
for kv in filter(None, os.environ.get("EXTRA", "").split(",")):
    a, w = (int(x, 0) for x in kv.split("="))
    words[a] = (None, w)
from ie import make_emu, OUT, screens as _screens  # noqa: E402
screens = lambda e: masked(_screens(e))  # noqa: E731
TAG = opt("--tag")


def masked(sc):
    """(top, bottom) without the swap-indicator pixel: the bottom screen's (359, 0) toggles on every buffer
    swap (GAME.md, first session), which makes a static screen look animated."""
    t, b = bytearray(sc[0]), bytearray(sc[1])
    pitch = len(b) // 240
    px = 4 if pitch >= 1600 else 2
    b[359 * px:360 * px] = bytes(px)
    return bytes(t), bytes(b)


seq = []
for step in script.split(","):
    k, n = step.rsplit("*", 1)
    seq += [None if k == "-" else k] * int(n)


def run(patched):
    emu = make_emu(st, new3ds="--old" not in sys.argv)
    if patched:
        for a, (o, n) in words.items():
            emu.write(a, n, 4)
        emu.write(P.FLAG, 0, 4)
    first = [{}, {}]
    pace = ["", ""]
    prev = [None, None]
    snaps = []
    for f, k in enumerate(seq, 1):
        if patched and "--force" in sys.argv:
            emu.write(P.FLAG, 2, 4)
        if k and k.startswith("touch:"):        # touch:X:Y*n holds a bottom-screen touch
            emu.touch = tuple(int(v) for v in k.split(":")[1:3]); emu.step(None)
        else:
            emu.touch = None; emu.step(k)
        for s, img in enumerate(screens(emu)):
            h = hashlib.md5(bytes(img)).hexdigest()
            first[s].setdefault(h, f)
            pace[s] += "1" if h != prev[s] else "0"
            prev[s] = h
        if TAG:
            import numpy as np
            t, b = screens(emu)
            snaps.append(np.concatenate([np.frombuffer(bytes(t), np.uint8)[::97], np.frombuffer(bytes(b), np.uint8)[::97]]))
    if TAG:
        import numpy as np
        np.save(os.path.join(OUT, f"menucmp_{TAG}_{int(patched)}.npy"), np.array(snaps))
    emu.close() if hasattr(emu, "close") else None
    return first, pace


import subprocess, json  # noqa: E402,E401
if os.environ.get("MENUCMP_CHILD"):
    first, pace = run(os.environ["MENUCMP_CHILD"] == "1")
    print(json.dumps([first, pace]))
    sys.exit()
res = []
for p in ("0", "1"):   # one Emu3DS per process
    out = subprocess.run([sys.executable] + sys.argv, env=dict(os.environ, MENUCMP_CHILD=p),
                         capture_output=True, text=True).stdout
    res.append(json.loads(out.strip().splitlines()[-1]))
(fo, po), (fp, pp) = res
for s, name in enumerate(("top", "bot")):
    both = sorted((fo[s][h], fp[s][h]) for h in fo[s] if h in fp[s])
    print(f"{name}: {len(fo[s])} images original, {len(fp[s])} patched, {len(both)} shared")
    print("  first VBlank orig/patch:", " ".join(f"{a}/{b}" for a, b in both[:80]))
    for i in range(0, len(seq), 60):
        print(f"  {i:4d} orig {po[s][i:i+60].count('1'):2d} patch {pp[s][i:i+60].count('1'):2d}")
if TAG:
    import numpy as np
    A = np.load(os.path.join(OUT, f"menucmp_{TAG}_0.npy")).astype(np.int16)
    B = np.load(os.path.join(OUT, f"menucmp_{TAG}_1.npy")).astype(np.int16)
    print("best original VBlank for each patched VBlank (window +-40), 'd' = diff of that match:")
    line = []
    for f in range(len(B)):
        lo, hi = max(0, f - 40), min(len(A), f + 40)
        d = np.abs(A[lo:hi] - B[f]).mean(axis=1)
        line.append(f"{f+1}:{lo + int(d.argmin()) + 1}" + ("" if d.min() < 2 else f"({d.min():.0f})"))
    for i in range(0, len(line), 20):
        print("  " + " ".join(line[i:i+20]))
