"""Player step under forced 60 Hz, with and without the "double the step duration" patch.

The field player moves tile by tile: StartMove (field CRO 0x00775084) stores a duration in
updates (walk 7, run 4...) at move+0x10 and resets the counter at move+0x12; every update the
counter goes up and X = start + 18 * counter / duration. Doubling the duration halves the
per-update step, which is what 60 Hz mode needs.

The patch is `patch60.patches()` (gated on the 60 Hz flag: duration x2 in StartMove, field anim
step x0.5). It is code, so it is written right after load_state, before the JIT compiles those
blocks; each mode runs in its own process for the same reason. CRO addresses are written through
the CRO's heap alias (CRO 0x0076A000 == heap 0x080BB000 in field.st).
Also measured: the player's walk/run animation frame (nw::anim controller frame at 0x08299568).

    .venv/bin/python games3ds/oras/notes/step_60hz.py [frames] [RIGHT,B+RIGHT,STICK]
(STICK = circle pad full right, e.g. B+STICK; STICK0.3 = tilted 0.3 right)
"""
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
STATE = os.path.join(ROOT, "games3ds/oras/states/field.st")
FLAG = 0x08C650C1
X = 0x0824A864
DUR = 0x08D20814  # u16 duration, u16 counter at +2 (field.st)
CRO_TO_HEAP = 0x080BB000 - 0x0076A000
ANIM = 0x08299568
MODES = ("30 Hz orig", "30 Hz + patch", "60 Hz forced", "60 Hz + patch")


def child(mode, keys, frames):
    sys.path.insert(0, os.path.join(ROOT, "games3ds", "tools"))
    from emu3ds import Emu3DS
    emu = Emu3DS(os.path.join(ROOT, "roms", "Pokemon Omega Ruby.3ds"))
    emu.run(1)
    emu.load_state(STATE)
    if "patch" in mode:
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        from patch60 import apply
        apply(emu, os.environ["PATCH_NAMES"].split(",") if os.environ.get("PATCH_NAMES") else None)
    xs, durs, an, na = [], set(), 0.0, 0
    prev, pend = emu.read(ANIM, "f32"), 0.0
    for _ in range(frames):
        if "60" in mode:
            emu.write(FLAG, 0, 1)
        ks = keys.split("+")
        for k in [k for k in ks if k.startswith("STICK")]:
            emu.stick = (float(k[5:] or 1.0), 0.0)
            ks.remove(k)
        emu.step("+".join(ks) or None)
        xs.append(emu.read(X, "f32"))
        durs.add(emu.read(DUR, "u16"))
        cur = emu.read(ANIM, "f32")
        end = emu.read(ANIM + 8, "f32")  # loop length; count only while a moving loop plays
        if end > 1 and end == pend:
            an += (cur - prev) % end
            na += 1
        prev, pend = cur, end
    ch = [i for i in range(1, len(xs)) if xs[i] != xs[i - 1]]
    rate = (xs[ch[-1]] - xs[ch[0] - 1]) / (ch[-1] - ch[0] + 1) if ch else 0.0
    print(f"RATE {rate:.4f} {an / max(na, 1):.3f} {max(durs)}")


if __name__ == "__main__":
    if sys.argv[1:2] == ["--child"]:
        child(sys.argv[2], sys.argv[3], int(sys.argv[4]))
        sys.exit()
    frames = int(sys.argv[1]) if len(sys.argv) > 1 else 60
    print(f"{frames} VBlanks from field.st, per VBlank: player X, anim frame, max step duration")
    print(f"{'keys':8} " + " ".join(f"{m:>20}" for m in MODES) + "  X ratio 60+patch/orig")
    for keys in (sys.argv[2].split(",") if len(sys.argv) > 2 else ("RIGHT", "B+RIGHT", "STICK")):
        res = []
        for m in MODES:
            r = subprocess.run([sys.executable, __file__, "--child", m, keys, str(frames)],
                               capture_output=True, text=True)
            line = [l for l in r.stdout.splitlines() if l.startswith("RATE")]
            res.append(line[0][5:] if line else "crash")
        try:
            ratio = float(res[3].split()[0]) / float(res[0].split()[0])
        except ValueError:
            ratio = float("nan")
        print(f"{keys:8} " + " ".join(f"{s:>20}" for s in res) + f"  {ratio:.3f}")
