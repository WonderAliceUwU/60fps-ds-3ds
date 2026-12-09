"""Battle timeline in original time: original (30) vs patch (60 with the "Battles at 60" extra).
Time t counts steps in 30 fps units: a step that ran with the gate flag (60) counts 0.5, others 1, so
both runs share one clock whatever speed DeSmuME reaches.
    battle_probe.py original|patch <state> <script> [--shots t1,t2,...] [--codes main|all]
<script>: comma list "t:KEYS:dur" (t and dur in 30 fps steps), e.g. "0:A:3,20:A:3" (FIGHT, first move).
Prints events (hooked functions, first/last t of each run of calls) and the end t.
Hooks are in EVENTS below; add addresses as they are found."""
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "../../../tools"))
from ds import Emu
from codes import read_groups, split_groups, chunked, load_game

EVENTS = {  # address: name (overlay addresses only valid while that overlay is loaded)
    0x02262988: "hp_gauge_task",
    0x022629DC: "exp_gauge_task",
    0x0221FC44: "anim_script_exec",
    0x022204C4: "anim_cmd_delay",
    0x0221FC68: "anim_start_task",
    0x02002328: "render_text",
    0x020146C0: "particles_update",
    0x0200F174: "start_screen_fade",
    0x0203D1B8: "battle_app_init",
    0x0203D1D0: "battle_app_exit",
}
EXTRA_EVENTS = {}  # filled by other scripts that import this one

def main():
    mode, state, script = sys.argv[1], sys.argv[2], sys.argv[3]
    shots = [float(x) for x in arg("--shots", "").split(",") if x]
    end = float(arg("--end", "300"))
    e = Emu("roms/Pokemon Platinum.nds")
    e.load_state(f"games/plat/states/{state}.dst")
    if mode == "patch":
        main_g, extras = split_groups(read_groups("games/plat/codes.txt"))
        guard = load_game("games/plat")["guard"]  # delivered form: parts, block writes, guard
        codes = [c for p in chunked([c for _, cs in main_g for c in cs], guard, True) for c in p]
        for name, cs in extras:
            if name in arg("--extras", "Battles at 60").split("|"):
                codes += [c for p in chunked(cs, guard, True) for c in p]
        e.set_codes(codes)
    inputs = []
    if script.startswith("every"):  # "every<N>:<KEYS>": press KEYS for 3 steps every N steps
        n, ks = script[5:].split(":")
        script = ",".join(f"{t}:{ks}:3" for t in range(0, int(end), int(n)))
    for item in script.split(","):
        t, keys, dur = item.split(":")
        inputs.append((float(t), keys, float(dur)))
    clock = {"t": 0.0}
    def stepped(em):
        clock["t"] += 0.5 if (mode == "patch" and em.read(0x023DF0F0, "u8")) else 1.0
    e.on_exec(0x02000DF8, stepped)
    runs = {}
    def mk(name):
        def h(em):
            r = runs.setdefault(name, [])
            t = clock["t"]
            if r and t - r[-1][1] <= 1.0:
                r[-1][1] = t; r[-1][2] += 1
            else:
                r.append([t, t, 1])
        return h
    for a, n in {**EVENTS, **EXTRA_EVENTS}.items():
        e.on_exec(a, mk(n))
    out = f"out/plat_probe_{mode}"
    shots = sorted(shots)
    while clock["t"] < end:
        keys = [k for t, ks, d in inputs if t <= clock["t"] < t + d for k in ks.split("+")]
        e.step(keys)
        if shots and clock["t"] >= shots[0]:
            e.screenshot(f"{out}/t{shots[0]:g}.png"); shots.pop(0)
    for n, r in sorted(runs.items(), key=lambda kv: kv[1][0][0]):
        print(f"{n:20s} " + " ".join(f"{a:g}-{b:g}({c})" for a, b, c in r[:int(arg("--runs", "12"))]))
    print(f"end t={clock['t']:g} frames={e.frame}")

def arg(name, default):
    return sys.argv[sys.argv.index(name) + 1] if name in sys.argv else default

if __name__ == "__main__":
    main()
