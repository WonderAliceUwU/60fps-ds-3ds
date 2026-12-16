"""Real-60 A/B: run the original (state <st>) and the real-60 patch (state <st>_real, made with
real60.py) with the same per-VBlank input and print chosen floats/ints side by side.
Usage: ab60.py <st> "<steps>" <every> addr[:i]...   (":i" = read as s32)
The patched side loads the same state and applies build_real.words() (code hooks + Mario table) at
load; REAL_STATE=<st>_r2 = a state entered with the patch. <st> may be a Retroid .cst saved with the
mod (see load())."""
import os, sys, subprocess, json
sys.path.insert(0, os.path.dirname(__file__))
import sm, patch60

def load(state, patched, debug=False):
    """Bench state name, or a .cst path (Retroid state saved with the mod: the original side gets
    every mod word, table entry included, written back to code.bin's value and VARS cleared)."""
    import build_real
    words = build_real.words()
    if state.endswith(".cst"):
        if patched:
            return sm.make_patched(words, state, debug)
        emu = sm.make_emu(state, debug=debug)
        sm.apply(emu, sm.orig_words(words))
        for a in range(patch60.VARS, patch60.VARS + 0x40, 4):
            emu.write(a, 0, 4)
        return emu
    path = os.path.join(sm.STATES, state + ".st")
    return sm.make_patched(words, path, debug) if patched else sm.make_emu(path, debug=debug)


def run(state, patched, script, every, specs):
    emu = load(state, patched)
    rows, n = [], 0
    def rd():
        return [emu.read(a, "s32") if t == "i" else round(emu.read(a, "f32"), 3) for a, t in specs]
    rows.append((0, rd(), 1))
    last = sm.tophash(emu)
    for step in script.split():
        k, f = step.rsplit(":", 1)
        if k.startswith("S="):       # S=x,y[+KEYS]: stick (and keys) held together
            st_, _, keys_ = k[2:].partition("+")
            emu.stick = tuple(map(float, st_.split(","))); k = keys_ or "w"
        for _ in range(int(f)):
            emu.step(None if k == "w" else k); n += 1
            h = sm.tophash(emu); ch = int(h != last); last = h
            if n % every == 0:
                rows.append((n, rd(), ch))
        emu.stick = None
    emu.screenshot(f"{sm.OUT}/shots/ab60_{os.path.basename(state)}_{int(patched)}.png")
    return rows

if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "--side":
        st, patched, script, every = sys.argv[2], sys.argv[3] == "1", sys.argv[4], int(sys.argv[5])
        specs = json.loads(sys.argv[6])
        print(json.dumps(run(st, patched, script, every, specs)))
        sys.exit()
    st, script, every = sys.argv[1], sys.argv[2], int(sys.argv[3])
    specs = []
    for x in sys.argv[4:]:
        a, _, t = x.partition(":"); specs.append((int(a, 16), t))
    me = os.path.abspath(__file__)
    procs = [subprocess.Popen([sys.executable, me, "--side", s, p, script, str(every), json.dumps(specs)],
                              stdout=subprocess.PIPE, text=True) for s, p in ((st, "0"), (os.environ.get("REAL_STATE", st), "1"))]
    o, r = [json.loads(p.communicate()[0]) for p in procs]
    for (n, a, _), (_, b, ch) in zip(o, r):
        print("%5d  %s  |  %s" % (n, " ".join(f"{x:>10}" for x in a), " ".join(f"{x:>10}" for x in b)))
