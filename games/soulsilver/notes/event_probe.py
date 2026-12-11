"""Overworld event timeline in original (30 fps) time: original vs patch (60 with the extras).
    event_probe.py <state> <script> [--end T] [--extras "A|B"] [--runs N] [--main-only]
Runs original and patch in two processes (two Emu in one process crash), prints both event lists
(battle_probe.py format, compared with probe_cmp.py rules) and the map object positions compared at
the same t (every whole t): max |dx|, |dz| in pixels per object and the t where it is worst.
<script>: "t:KEYS:dur,..." in 30 fps steps, or "every<N>:<KEYS>". t counts 0.5 per step at 60 (FLAG)."""
import sys, os, json, subprocess
sys.path.insert(0, os.path.dirname(__file__))
from battle_probe import codes_for, parse_script, G, arg
from ds import Emu

EVENTS = {
    0x02002298: "render_text",
    0x0200FA24: "start_screen_fade",
    0x0200FB2C: "exec_screen_fade",
    0x0203FF44: "script_task",
    0x020627B0: "walk_on_spot",
    0x020202EC: "text_printer",       # SysTask_RunTextPrinter (sigfind Plat 0x0201D97C)
}
PLAYSE = 0x0200604C                   # PlaySE(r0 id): called by InitJump with SE 1546
WALK = 0x020624CC

def run(mode, state, script, end, out):
    e = Emu("roms/Pokemon SoulSilver.nds")
    e.load_state(f"{G}/states/{state}.dst")
    if mode == "patch":
        e.set_codes(codes_for([] if "--main-only" in sys.argv else arg("--extras", "Battles at 60").split("|")))
    inputs = parse_script(script, end)
    clock = {"t": 0.0, "n60": 0, "n": 0, "ev": 0}
    def stepped(em):
        f = mode == "patch" and em.read(0x023DF0F0, "u8")
        clock["t"] += 0.5 if f else 1.0
        clock["n"] += 1
        if mode == "patch" and em.read(0x023DF0F9, "u8") == 2:
            clock["ev"] += 1
            clock["n60"] += 1 if em.read(0x023DF0FA, "u8") else 0
    e.on_exec(0x02000DF8, stepped)
    runs, objs = {}, {}
    def add(name):
        r = runs.setdefault(name, [])
        t = clock["t"]
        if r and t - r[-1][1] <= 1.0:
            r[-1][1] = t; r[-1][2] += 1
        else:
            r.append([t, t, 1])
    for a, n in EVENTS.items():
        e.on_exec(a, lambda em, n=n: add(n))
    def walk(em):
        r = em.regs()
        objs.setdefault(r["r0"], len(objs))
        add(f"walk{objs[r['r0']]}_d{r['r1']}")
    e.on_exec(WALK, walk)
    e.on_exec(PLAYSE, lambda em: add(f"se{em.regs()['r0']}"))
    # SysTasks (not the free-overworld ones): the original records callbacks at the dispatch, the patch
    # hooks the entries of the callbacks the original saw (out/ss_ev_tasks.json, original runs first)
    BASE = {0x0205F12D, 0x02068BFD, 0x021EB56D, 0x021F69C1, 0x021FA565, 0x021FA7F9, 0x021FD4F5,
            0x0225A321, 0x021FA6E1, 0x021FA71D}
    vbm = e.read(0x021D110C + 0x1C)
    if mode == "original":
        cbs = set()
        def disp(em):
            r = em.regs()
            if r["r2"] not in BASE and r["r5"] != vbm:
                cbs.add(r["r2"]); add(f"task_{r['r2'] & 0xFFFFF:05X}")
        e.on_exec(0x0201F8A8, disp)
    else:
        for c in json.load(open("out/ss_ev_tasks.json")):
            e.on_exec(c & ~1, lambda em, c=c: add(f"task_{c & 0xFFFFF:05X}"))
    def mobj(em):  # map object task (0x0205F12C, param r1 = map object): track every object
        objs.setdefault(em.regs()["r1"], len(objs))
    e.on_exec(0x0205F12C, mobj)
    pos, act = {}, {}
    while clock["t"] < end:
        keys = [k for t, ks, d in inputs if t <= clock["t"] < t + d for k in ks.split("+")]
        e.step(keys)
        if clock["t"] == int(clock["t"]):
            for o, i in objs.items():
                pos.setdefault(i, {})[int(clock["t"])] = (e.read(o + 0x70, "s32") / 4096, e.read(o + 0x78, "s32") / 4096)
        for o, i in list(objs.items()):  # movement action (+0xA4) changes, as events
            a = e.read(o + 0xA4, "u8")
            if act.get(i) != a:
                act[i] = a
                if a != 0xFF: add(f"obj{i}_act{a:02X}")
    if mode == "original":
        json.dump(sorted(cbs), open("out/ss_ev_tasks.json", "w"))
    json.dump({"runs": runs, "pos": pos, "end": clock["t"], "frames": e.frame, "n": clock["n"],
               "ev": clock["ev"], "n60": clock["n60"]}, open(out, "w"))

def main():
    state, script = sys.argv[1], sys.argv[2]
    end = float(arg("--end", "300"))
    if "--mode" in sys.argv:
        run(arg("--mode", ""), state, script, end, arg("--out", "")); return
    os.makedirs("out", exist_ok=True)
    res = {}
    for m in ("original", "patch"):
        p = f"out/ss_ev_{m}.json"
        subprocess.run([sys.executable, __file__] + sys.argv[1:] + ["--mode", m, "--out", p], check=True)
        res[m] = json.load(open(p))
    for m in ("original", "patch"):
        r = res[m]
        open(f"out/ss_ev_{m}.txt", "w").write("".join(
            f"{n:18s} " + " ".join(f"{a:g}-{b:g}({c})" for a, b, c in rr) + "\n"
            for n, rr in sorted(r["runs"].items(), key=lambda kv: kv[1][0][0])))
        print(f"== {m}: end t={r['end']:g} frames={r['frames']} steps={r['n']} event steps={r['ev']} at 60={r['n60']}")
        for n, rr in sorted(r["runs"].items(), key=lambda kv: kv[1][0][0]):
            print(f"  {n:18s} " + " ".join(f"{a:g}-{b:g}({c})" for a, b, c in rr[:int(arg('--runs', '10'))]))
    print("== positions (px, same t): object max|dx| max|dz| at t")
    a, b = res["original"]["pos"], res["patch"]["pos"]
    for i in sorted(set(a) & set(b), key=int):
        ts = sorted(set(a[i]) & set(b[i]), key=int)
        dx = max(((abs(a[i][t][0] - b[i][t][0]), t) for t in ts), default=(0, 0))
        dz = max(((abs(a[i][t][1] - b[i][t][1]), t) for t in ts), default=(0, 0))
        print(f"  obj{i}: dx {dx[0]:.1f} at {dx[1]}  dz {dz[0]:.1f} at {dz[1]}")

if __name__ == "__main__":
    main()
