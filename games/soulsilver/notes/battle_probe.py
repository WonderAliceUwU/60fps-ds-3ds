"""Battle timeline in original time: original (30) vs patch (60 with the "Battles at 60" extra).
Port of games/plat/notes/battle_probe.py. Time t counts steps in 30 fps units: a step that ran with the
gate flag (60) counts 0.5, others 1, so both runs share one clock whatever speed DeSmuME reaches.
    battle_probe.py original|patch <state> <script> [--end T] [--shots t1,t2,...] [--extras "A|B"] [--runs N]
<script>: comma list "t:KEYS:dur" (t and dur in 30 fps steps), or "every<N>:<KEYS>" (KEYS for 3 steps
every N steps), or "rand<N>:<seed>[:touch]" (every N steps a random key, with touch also a random touch
on the bottom-screen battle buttons). KEYS "T@x/y" touches the bottom screen at (x, y). The codes are applied as delivered (guarded parts, block writes).
Prints events (hooked functions, first/last t of each run of calls), the share of battle steps at 60
and the end t."""
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "../../../tools"))
from ds import Emu
from codes import read_groups, split_groups, chunked, load_game

EVENTS = {  # address: name (overlay addresses only valid while that overlay is loaded)
    0x0225FFDC: "hp_gauge_task",       # ov12 Task_UpdateHPGauge (sigfind Plat ov16 0x02262988)
    0x02260030: "exp_gauge_task",      # ov12 Task_UpdateExpGauge (Plat ov16 0x022629DC)
    0x0221BE44: "anim_script_exec",    # ov7 BattleAnimScript_Execute (Plat ov12 0x0221FC44)
    0x0221C6EC: "anim_cmd_delay",      # ov7 BattleAnimScriptCmd_Delay (Plat ov12 0x022204C4)
    0x0221BE68: "anim_start_task",     # ov7 BattleAnimSystem_StartTask (Plat ov12 0x0221FC68)
    0x02002298: "render_text",         # RenderText (Plat 0x02002328)
    0x02015460: "particles_update",    # ParticleSystem_UpdateAll
    0x0200FA24: "start_screen_fade",   # Plat 0x0200F174
    0x0203E3A8: "battle_app_init",
    0x0203E3C0: "battle_app_exit",
}
EXTRA_EVENTS = {}  # filled by other scripts that import this one
G = "games/soulsilver"

def codes_for(extras):
    main_g, ex = split_groups(read_groups(os.environ.get("SS_CODES", f"{G}/codes.txt")))
    g = load_game(G)
    codes = [c for p in chunked([c for _, cs in main_g for c in cs], g["guard"], g.get("blocks")) for c in p]
    for name, cs in ex:
        if name in extras:
            codes += [c for p in chunked(cs, g["guard"], g.get("blocks")) for c in p]
    return codes

TOUCHES = ["T@128/90", "T@40/170", "T@128/170", "T@216/170",            # FIGHT, BAG, RUN, POKEMON
           "T@64/60", "T@192/60", "T@64/120", "T@192/120", "T@128/178"]  # moves 1-4, cancel
def parse_script(script, end):
    if script.startswith("rand"):
        import random
        n, seed, *touch = script[4:].split(":")
        rng = random.Random(int(seed))
        pool = ["A", "A", "A", "B", "UP", "DOWN", "LEFT", "RIGHT"] + (TOUCHES if touch else [])
        script = ",".join(f"{t}:{rng.choice(pool)}:3" for t in range(0, int(end), int(n)))
    if script.startswith("every"):
        n, ks = script[5:].split(":")
        script = ",".join(f"{t}:{ks}:3" for t in range(0, int(end), int(n)))
    out = []
    for item in script.split(","):
        if item:
            t, keys, dur = item.split(":")
            out.append((float(t), keys, float(dur)))
    return out

def main():
    mode, state, script = sys.argv[1], sys.argv[2], sys.argv[3]
    shots = sorted(float(x) for x in arg("--shots", "").split(",") if x)
    end = float(arg("--end", "300"))
    e = Emu("roms/Pokemon SoulSilver.nds")
    e.load_state(f"{G}/states/{state}.dst")
    if mode == "patch":
        e.set_codes(codes_for(arg("--extras", "Battles at 60").split("|")))
    inputs = parse_script(script, end)
    clock = {"t": 0.0, "n60": 0, "nb": 0}
    def stepped(em):
        f = mode == "patch" and em.read(0x023DF0F0, "u8")
        clock["t"] += 0.5 if f else 1.0
        if mode == "patch" and em.read(0x023DF0F9, "u8"):
            clock["nb"] += 1
            clock["n60"] += 1 if em.read(0x023DF0FA, "u8") else 0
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
    out = f"out/ss_probe_{mode}"
    while clock["t"] < end:
        if e.frame > 3 * end + 600:  # the step clock stopped (hang, or a screen outside the main loop)
            os.makedirs(out, exist_ok=True); e.screenshot(f"{out}/stall.png")
            print(f"STALL at t={clock['t']:g} frame={e.frame} pc={e.regs()['r15']:08X}"); break
        keys = [k for t, ks, d in inputs if t <= clock["t"] < t + d for k in ks.split("+")]
        touch = [k for k in keys if k.startswith("T@")]
        if touch:
            e.e.input.touch_set_pos(*map(int, touch[0][2:].replace("/", ",").split(",")))
        else:
            e.e.input.touch_release()
        e.step([k for k in keys if not k.startswith("T@")])
        if shots and clock["t"] >= shots[0]:
            os.makedirs(out, exist_ok=True)
            e.screenshot(f"{out}/t{shots[0]:g}.png"); shots.pop(0)
    for n, r in sorted(runs.items(), key=lambda kv: kv[1][0][0]):
        print(f"{n:18s} " + " ".join(f"{a:g}-{b:g}({c})" for a, b, c in r[:int(arg("--runs", "12"))]))
    print(f"end t={clock['t']:g} frames={e.frame} battle steps={clock['nb']} at 60={clock['n60']}")

def arg(name, default):
    return sys.argv[sys.argv.index(name) + 1] if name in sys.argv else default

if __name__ == "__main__":
    main()
