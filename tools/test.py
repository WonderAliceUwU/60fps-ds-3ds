"""Run a test: original 30 fps against patched 60 fps, and summarize the result.

    python tools/test.py games/<game>/tests/<test>.json [--detail] [--only original|patch]
    python tools/test.py games/<game>/tests/            # every test in the folder

Test format (paths relative to the game folder):
{
  "description": "wall jump with a short press",
  "state": "states/2.dst",              // CLEAN savestate (saved with cheats off)
  "frames": 120,                         // VBlank frames = real time (60 per second)
  "inputs": [[0, 30, "RIGHT"], [10, 4, "A"]],   // [start, duration, "KEYS"]
  "touch": [[4, 3, 60, 100, 200, 100]],  // [start, duration, x0, y0, x1, y1]: stylus swipe (a tap if
                                         // x0,y0 == x1,y1), same time units as "inputs"
  "recording": "recordings/x.json",      // instead of "inputs", made with play.py
  "watch": {"x": ["022A1874", "s32"], "hp": ["022962B4", "u16"]},
  "relative": ["x"],                     // compare displacement from the first sample, not the value
  "scale": {"vx": 2},                    // multiply the patched value (per-step speed should be half)
  "count": {"limiter": "020067BC"},      // times an address is executed
  "poke_on_exec": [["0207D014", "021270CC", 0]],  // when the 1st address runs, write the u32 value at
                                         // the 2nd (both runs): e.g. fix an RNG seed so that both
                                         // versions take the same random branch (the patch calls the
                                         // RNG twice as often). Not on an address used by "count".
  "counter": "02296248",                 // the game's global step counter: gives real steps/s
                                         // ("exec:02000E28" = times that address runs, once per step)
  "axis": "steps",                       // "time" (default, frame by frame) or "steps" (step k vs step 2k)
  "inputs_in_steps": true,               // with axis "steps": input start/duration in original steps
  "factor": 2,                           // patched steps per original step for axis "steps"
  "every": 10,                           // sampling for --detail
  "tolerance": 0.15,                     // maximum accepted relative difference
  "screenshots": [60]                    // frames to save as images (out/)
}

"axis": "steps" compares in game time and does not depend on DeSmuME reaching 60 (on this
Mac it may not, where the Retroid does). "time" is the real felt-speed test.

Pass criterion: the same trajectory in both versions. Up to ~15 % is input
discretization (a 4-frame tap is 2 steps at 30 and 4 at 60).
"""
from __future__ import annotations

import glob
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from codes import load_game, read_codes  # noqa: E402
from ds import Emu, parse_addr, parse_keys  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def game_dir_of(test_path: str) -> str:
    d = os.path.dirname(os.path.abspath(test_path))
    while d != "/" and not os.path.exists(os.path.join(d, "game.json")):
        d = os.path.dirname(d)
    if d == "/":
        raise SystemExit("No game.json found above the test")
    return d


def one_run(emu: Emu, spec: dict, gdir: str, codes, label: str):
    inputs = spec.get("inputs", [])
    state = spec.get("state")
    if "recording" in spec:
        rec = json.load(open(os.path.join(gdir, spec["recording"])))
        inputs = rec["inputs"]
        state = state or rec["state"]
        if rec.get("cheats"):
            print("WARNING: the recording started with cheats on; its state is not clean")
    emu.load_state(os.path.join(gdir, state))
    emu.set_codes(codes)
    watch = {k: (parse_addr(a), typ) for k, (a, typ) in spec.get("watch", {}).items()}
    gexec = [0]
    gexec_addr = None
    if "counter" in spec and str(spec["counter"]).startswith("exec:"):
        gexec_addr = parse_addr(spec["counter"][5:])
        emu.on_exec(gexec_addr, lambda _e: gexec.__setitem__(0, gexec[0] + 1))
    elif "counter" in spec:
        watch["_G"] = (parse_addr(spec["counter"]), "u32")
    counts = {k: 0 for k in spec.get("count", {})}
    for name, addr in spec.get("count", {}).items():
        def inc(_e, n=name):
            counts[n] += 1
        emu.on_exec(parse_addr(addr), inc)
    for addr, waddr, val in spec.get("poke_on_exec", []):
        emu.on_exec(parse_addr(addr), lambda e, w=parse_addr(waddr), v=val: e.write(w, v))
    shots = set(spec.get("screenshots", []))
    trace = []
    in_steps = spec.get("axis") == "steps" and spec.get("inputs_in_steps")
    factor = spec.get("factor", 2) if label == "patch" else 1
    gaddr = parse_addr(spec["counter"]) if "counter" in spec and gexec_addr is None else None

    def gread():
        return gexec[0] if gexec_addr is not None else emu.read(gaddr)
    g0 = gread() if "counter" in spec else 0
    for f in range(spec["frames"]):
        now = (gread() - g0) / factor if in_steps else f
        held = []
        for start, dur, keys in inputs:
            if start <= now < start + dur:
                held += parse_keys(keys)
        pos = None
        for start, dur, x0, y0, x1, y1 in spec.get("touch", []):
            if start <= now < start + dur:
                t = min((now - start) / max(dur - 1, 1), 1)
                pos = (round(x0 + (x1 - x0) * t), round(y0 + (y1 - y0) * t))
        if pos:
            emu.e.input.touch_set_pos(*pos)
        else:
            emu.e.input.touch_release()
        emu.step(held)
        row = {k: emu.read(a, typ) for k, (a, typ) in watch.items()}
        if gexec_addr is not None:
            row["_G"] = gexec[0]
        trace.append(row)
        if f in shots:
            name = os.path.splitext(os.path.basename(spec["_path"]))[0]
            emu.screenshot(os.path.join(ROOT, "out", f"{name}_{label}_f{f}.png"))
    if gexec_addr is not None:
        emu.on_exec(gexec_addr, None)
    for addr in list(spec.get("count", {}).values()) + [p[0] for p in spec.get("poke_on_exec", [])]:
        emu.on_exec(parse_addr(addr), None)
    return trace, counts


def by_steps(spec, a, b):
    """Pair original step k with patched step factor*k (game time, not real time), so the
    result does not depend on whether the emulator reaches 60."""
    factor = spec.get("factor", 2)

    def index(tr):
        g0, d = tr[0]["_G"], {}
        for r in tr:
            d[r["_G"] - g0] = r  # last frame of each step
        return d
    ia, ib = index(a), index(b)
    pairs = [(ia[k], ib[factor * k]) for k in sorted(ia) if factor * k in ib]
    return [p[0] for p in pairs], [p[1] for p in pairs]


def fps_line(spec, a, b):
    if "counter" not in spec:
        return
    secs = len(a) / 60
    fa = (a[-1]["_G"] - a[0]["_G"]) / secs
    fb = (b[-1]["_G"] - b[0]["_G"]) / secs
    print(f"real steps/s: original {fa:.1f}, patch {fb:.1f}")


def compare(spec: dict, a, b, detail: bool):
    tol = spec.get("tolerance", 0.15)
    fps_line(spec, a, b)
    axis = spec.get("axis", "time")
    if axis == "steps":
        if "counter" not in spec:
            raise SystemExit('"axis": "steps" needs "counter" (address of the step counter)')
        a, b = by_steps(spec, a, b)
        print(f"comparing by game steps ({len(a)} points; the patch advances {spec.get('factor', 2)} "
              f"steps per original step)")
        if len(a) < 2:
            print("FAIL: no comparable steps")
            return False
    rel = set(spec.get("relative", []))
    rows, ok_all = [], True
    for k in spec.get("watch", {}):
        sa = [r[k] for r in a]
        sb = [r[k] * spec.get("scale", {}).get(k, 1) for r in b]
        if k in rel:
            sa = [v - sa[0] for v in sa]
            sb = [v - sb[0] for v in sb]
        ref = max(max(abs(v) for v in sa), 1)
        worst = max(abs(x - y) for x, y in zip(sa, sb)) / ref
        at = max(range(len(sa)), key=lambda i: abs(sa[i] - sb[i]))
        ok = worst <= tol
        ok_all &= ok
        rows.append((k, sa[-1], sb[-1], worst, at, ok))
    col = "at step" if axis == "steps" else "at f"
    print(f"{'value':<14}{'original':>12}{'patch':>12}{'worst':>10}{col:>8}  ")
    for k, va, vb, w, at, ok in rows:
        print(f"{k:<14}{va:>12}{vb:>12}{w:>9.1%}{at:>8}  {'OK' if ok else 'FAIL'}")
    if detail:
        step = spec.get("every", 10)
        keys = list(spec.get("watch", {}))
        print(("\nstep  " if axis == "steps" else "\nf     ") + "".join(f"{k + ' o':>12}{k + ' p':>12}" for k in keys))
        for f in range(0, len(a), step):
            print(f"{f:<6}" + "".join(f"{a[f][k]:>12}{b[f][k]:>12}" for k in keys))
    return ok_all


def run_test(path: str, detail=False, only=None, emu_cache={}):
    spec = json.load(open(path))
    spec["_path"] = path
    gdir = game_dir_of(path)
    g = load_game(gdir)
    rom = os.path.join(ROOT, g["rom"])
    if rom not in emu_cache:
        emu_cache[rom] = Emu(rom)
    emu = emu_cache[rom]
    codes = read_codes(os.path.join(gdir, "codes.txt"))
    print(f"== {os.path.relpath(path, gdir)}: {spec.get('description', '')}")
    if only:
        tr, cnt = one_run(emu, spec, gdir, codes if only == "patch" else [], only)
        keys = list(spec.get("watch", {}))
        for f in range(0, len(tr), spec.get("every", 10)):
            print(f"f{f:<5}" + "  ".join(f"{k}={tr[f][k]}" for k in keys))
        if cnt:
            print("count:", cnt)
        return True
    a, ca = one_run(emu, spec, gdir, [], "original")
    b, cb = one_run(emu, spec, gdir, codes, "patch")
    ok = compare(spec, a, b, detail)
    for k in ca:
        print(f"count {k}: original {ca[k]}, patch {cb[k]}")
    return ok


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    detail = "--detail" in sys.argv
    only = None
    if "--only" in sys.argv:
        only = sys.argv[sys.argv.index("--only") + 1]
        args = [a for a in args if a != only]
    if not args:
        raise SystemExit(__doc__)
    paths = []
    for a in args:
        paths += sorted(glob.glob(os.path.join(a, "*.json"))) if os.path.isdir(a) else [a]
    results = {p: run_test(p, detail, only) for p in paths}
    if len(paths) > 1:
        print("\nSUMMARY: " + ", ".join(f"{os.path.basename(p)} {'OK' if r else 'FAIL'}"
                                        for p, r in results.items()))
    sys.exit(0 if all(results.values()) else 1)


if __name__ == "__main__":
    main()
