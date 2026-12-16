"""v1.4 timing of anything a key script reaches (field events, save screen, cutscenes), original vs
patch60_14, by image: each mode records both screens (downsampled, grey) every VBlank; `cmp`
finds, for every 10th VBlank of the original, the best-matching patch VBlank (offset in VBlanks;
a scene running 2x shows a growing negative offset).

Patch mode emulates the real enabler (60 Hz while DllField is loaded with our DUR hook; ENABLE=1
for the cutscene heartbeat) and applies hooks of CROs that load later (patch60_14.ANYWHERE) on
the VBlank they appear (cros14.loaded), as the mod's patched CRO files would be.

    .venv/bin/python games3ds/oras/notes/t_event14.py <orig|patch> <state> "<KEY*n,...>" <tag>
    .venv/bin/python games3ds/oras/notes/t_event14.py cmp <tag> [window]
Recordings: out/oras14/ev_<tag>_<mode>.npy (env EXCL=hook,... drops hooks).
Env CLEAN=1 (use it whenever a CRO loads DURING the recording, e.g. a wild encounter from the
field). Two bench traps: the default bench save dir has Schlemmes' mod in load/mods, and after
load_state Azahar's LayeredFS no longer applies (a CRO read later comes unpatched from the
update's RomFS, whatever load/mods holds). CLEAN=1 boots orig mode from out/oras14/orig/save
(no mods) and patch mode from out/oras14/evmod/save: a copy whose update .app (decrypted NCCH)
has the patched CROs of the last build (out/oras14/mod/.../romfs, written by build_mod --v14 /
make_release14.py) spliced in place of the originals, so DllField/DllBattle load patched, as on
the Retroid. Rebuild the mod after changing hooks.
"""
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
sys.path.insert(0, HERE)
OUT = os.path.join(ROOT, "out", "oras14")


def shot(emu):
    from PIL import Image
    data, w, h, pitch = emu.fb
    img = (Image.frombuffer("RGBX", (w, h), data, "raw", "BGRX", pitch, 1) if emu.pixfmt == 1
           else Image.frombuffer("RGB", (w, h), data, "raw", "BGR;16", pitch, 1))
    return np.asarray(img.convert("L").resize((w // 4, h // 4)), dtype=np.uint8)


def clean_save(mode):
    import shutil
    src = os.path.join(OUT, "orig", "save")
    if mode != "patch":
        return src
    save = os.path.join(OUT, "evmod", "save")
    if not os.path.isdir(save):
        shutil.copytree(src, save)
    shutil.rmtree(os.path.join(save, "Azahar", "load", "mods"), ignore_errors=True)
    cdir = "Azahar/sdmc/Nintendo 3DS/" + "0" * 32 + "/" + "0" * 32 + "/title/0004000e/0011c400/content"
    app = [os.path.join(save, cdir, f) for f in os.listdir(os.path.join(save, cdir)) if f.endswith(".app")][0]
    clean = open([os.path.join(src, cdir, f) for f in os.listdir(os.path.join(src, cdir))
                  if f.endswith(".app")][0], "rb").read()
    data = bytearray(clean)
    mod = os.path.join(OUT, "mod", "000400000011C400", "romfs")
    for name in sorted(os.listdir(mod)):
        orig = open(os.path.join(OUT, "cro", name), "rb").read()
        new = open(os.path.join(mod, name), "rb").read()
        at = clean.find(orig)
        assert at >= 0 and len(new) == len(orig), name
        data[at:at + len(new)] = new
    if open(app, "rb").read() != data:
        open(app, "wb").write(data)
    return save


def record(mode, state, script, tag):
    import emu14
    import patch60_14 as Q
    from ab14 import apply14
    from cros14 import loaded
    if os.environ.get("CLEAN"):
        emu14.SAVE14 = clean_save(mode)
    emu = emu14.new_emu14()
    emu.run(1)
    emu.load_state(state)
    excl = set(os.environ.get("EXCL", "").split(","))
    names = [h for h in Q.HOOKS if h not in excl]
    seen = {}
    if mode == "patch":
        bases = {c: b for c, b in loaded(emu).items() if c in Q.ANYWHERE}
        done, _ = apply14(emu, names, bases=bases)
        seen.update(bases)
        print("hooks", len(done), flush=True)
    frames, f = [], 0
    for part in script.split(","):
        key, n = part.split("*")
        for _ in range(int(n)):
            if mode == "patch":
                if emu.host(0x00775148) and emu.read(0x00775148) == Q.layout(["DUR"])[1]["DUR"][2] \
                        and not hasattr(Q, "CODE_ENABLER"):  # old builds: emulate the cheat
                    emu.write(Q.FLAG, 0, 1)
                for c, b in loaded(emu).items():
                    if c in Q.ANYWHERE and seen.get(c) != b:
                        seen[c] = b
                        mine = [h for h in names if Q.cro_of(h) == c]
                        if mine:
                            d, _ = apply14(emu, mine, bases={c: b})
                            print(f"VBlank {f}: {c} at {b:08X}, hooks {d}", flush=True)
            emu.step(None if key == "NONE" else key)
            frames.append(shot(emu))
            f += 1
    np.save(os.path.join(OUT, f"ev_{tag}_{mode}.npy"), np.stack(frames))
    print("frames", f, "flag", emu.read(Q.FLAG, "u8"))


def cmp(tag, window):
    o = np.load(os.path.join(OUT, f"ev_{tag}_orig.npy")).astype(np.int16)
    p = np.load(os.path.join(OUT, f"ev_{tag}_patch.npy")).astype(np.int16)
    rows = []
    for t in range(0, len(o), 10):
        lo, hi = max(0, t - window), min(len(p), t + window + 1)
        d = [np.abs(o[t] - p[k]).mean() for k in range(lo, hi)]
        m = min(d)  # static frames match many VBlanks: take the closest of the near-best ones
        k = min((k for k in range(len(d)) if d[k] <= m + 0.3), key=lambda k: abs(lo + k - t))
        rows.append(f"{t}:{lo + k - t:+d}({d[k]:.1f})")
    print(" ".join(rows))


if __name__ == "__main__":
    if sys.argv[1] == "cmp":
        cmp(sys.argv[2], int(sys.argv[3]) if len(sys.argv) > 3 else 40)
    else:
        record(*sys.argv[1:5])
