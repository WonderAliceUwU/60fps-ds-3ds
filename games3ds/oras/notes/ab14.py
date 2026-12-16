"""A/B on v1.4: the same state and keys, original (30 Hz) vs patch60_14 written in RAM + the
enabler (60 Hz forced while the patched field/battle CRO is loaded). Prints a float address'
value every `every` VBlanks for both, plus the hooks written, and saves end screenshots.
Each mode runs in its own process (code is written right after load_state, before the JIT).

    .venv/bin/python games3ds/oras/notes/ab14.py <state> <keys> <frames> <addr> [every]
    .venv/bin/python games3ds/oras/notes/ab14.py games3ds/oras/states/field14.st RIGHT 120 0x...
"""
import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
sys.path.insert(0, HERE)


def apply14(emu, names=None, bases=None):
    """Caves and code.bin hooks always; CRO hooks (and caves in that CRO's padding) where the
    v1.4 original word is in RAM (through the CRO's heap alias). Returns (names written,
    enabler sites). `bases`: runtime base of CROs that load anywhere (Q.ANYWHERE), e.g.
    {"DllSequence.cro": 0x6F3000}; their hooks are skipped without one."""
    import patch60_14 as Q
    bases = dict(bases or {})
    rt = {c: (bases.get(c) if c in Q.ANYWHERE else b) for c, b in Q.BASE.items()}
    from nopbisect import cro_alias
    caves, hooks = Q.layout(names)
    loaded, alias = {}, {}
    for name, (addr, orig, new) in hooks.items():  # which patched CROs are in RAM now
        c = Q.cro_of(name)
        if not c or Q.HOOKS[name][2] == "word" or rt[c] is None:
            continue
        a = addr - Q.BASE[c] + rt[c]
        if emu.host(a) and emu.read(a) == orig:
            loaded[c] = True
            alias.setdefault(c, cro_alias(emu, a))
    for a, w in caves.items():
        c = next((c for c, (lo, hi) in Q.GAP.items() if lo <= a < hi), None)
        if c is None:
            emu.write(a, w, 4)
        elif loaded.get(c):
            emu.write(a - Q.BASE[c] + rt[c] + alias[c], w, 4)
    done, sites = [], []
    for name, (addr, orig, new) in hooks.items():
        how = Q.HOOKS[name][2]
        at, o = addr, orig
        if how == "word":  # the mod patches the thunk instruction; RAM check = the linked word
            if not emu.host(addr) or emu.read(addr) != orig or emu.read(addr - 4) != 0xE51FF004:
                continue  # (every thunk has the same instruction: only the word tells them apart)
            at, o, new = addr - 4, 0xE51FF004, Q.branch(0xEA000000, addr - 4, new)
        c = Q.cro_of(name)
        if c:
            if not loaded.get(c):
                continue
            at = at - Q.BASE[c] + rt[c]
            if not emu.host(at) or emu.read(at) != o:
                continue
            emu.write(at + alias[c], new, 4)
            if name in ("DUR", "MOTB"):
                sites.append(at)
        else:
            emu.write(at, new, 4)
        done.append(name)
    if not hasattr(Q, "CODE_ENABLER"):  # builds before VBL's own enabler: emulate the cheat
        emu.write(Q.ENABLE, 1, 4)
    return done, sites


def child(mode, state, keys, frames, addr, every):
    import emu14
    import patch60_14 as Q
    emu = emu14.new_emu14()
    emu.load_state(state)
    done, sites = apply14(emu) if mode == "patch" else ([], [])
    vals = []
    for i in range(frames):
        if sites and not hasattr(Q, "CODE_ENABLER"):
            emu.write(Q.FLAG, 0, 1)
        emu.step(keys)
        if i % every == every - 1:
            vals.append(round(emu.read(addr, "f32"), 2) if addr else None)
    emu.screenshot(os.path.join(ROOT, "out", "oras14", "shots", f"ab_{mode}.png"))
    print(json.dumps({"done": done, "vals": vals, "flag": emu.read(Q.FLAG, "u8")}))


if __name__ == "__main__":
    if sys.argv[1] == "--child":
        _, _, mode, state, keys, frames, addr, every = sys.argv
        child(mode, state, keys, int(frames), int(addr, 0), int(every))
        sys.exit()
    state, keys, frames, addr = sys.argv[1:5]
    every = sys.argv[5] if len(sys.argv) > 5 else "10"
    res = {}
    for mode in ("orig", "patch"):
        r = subprocess.run([sys.executable, __file__, "--child", mode, state, keys, frames, addr,
                            every], capture_output=True, text=True)
        lines = [ln for ln in r.stdout.splitlines() if ln.startswith("{")]
        if not lines:
            raise SystemExit(r.stderr[-2000:])
        res[mode] = json.loads(lines[-1])
    print("hooks written:", len(res["patch"]["done"]), "flag after:", res["patch"]["flag"])
    print("missing:", sorted(set(__import__("patch60_14").HOOKS) - set(res["patch"]["done"])))
    for k, (a, b) in enumerate(zip(res["orig"]["vals"], res["patch"]["vals"])):
        print(f"{(k + 1) * int(every):5d}  orig {a}  patch {b}")
