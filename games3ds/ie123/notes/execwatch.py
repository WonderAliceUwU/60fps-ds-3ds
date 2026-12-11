"""Runtime proof that dead-code candidates never run: the first word of every unreferenced function
(deadcode.py, code.bin and ina_main1) becomes `bl TRAP`; TRAP stores LR in TRAPHIT and spins. If a candidate runs, the game
hangs and the script prints which function (LR - 4) it was.

    .venv/bin/python games3ds/ie123/notes/execwatch.py <state> <frames> [keys|-|tap] [--exclude a,b]
"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import deadcode  # noqa: E402
from hook import assemble, branch  # noqa: E402

TRAP, TRAPHIT = 0x258FF0, 0x42FF00


def candidates():
    """First word of every unreferenced function in code.bin and ina_main1 (deadcode.py)."""
    return [s for m in ("code", "m1") for s, _ in deadcode.candidates(m)]


def arm(emu, exclude=()):
    for a, w in assemble(TRAP, f"ldr ip, =0x{TRAPHIT:X}; str lr, [ip]; b .; .ltorg").items():
        emu.write(a, w, 4)
    emu.write(TRAPHIT, 0, 4)
    c = [s for s in candidates() if s not in exclude]
    armed = []
    for s in c:
        try:
            emu.write(s, branch(0xEB000000, s, TRAP), 4); armed.append(s)
        except ValueError:      # ina_main1 not loaded (menus, other games)
            pass
    return armed


if __name__ == "__main__":
    from ie import make_emu
    a = sys.argv[1:]
    ex = set(int(x, 0) for x in a[a.index("--exclude") + 1].split(",")) if "--exclude" in a else set()
    st, n = a[0], int(a[1]); keys = a[2] if len(a) > 2 and not a[2].startswith("--") else "-"
    emu = make_emu(st, new3ds="old" not in os.environ.get("MODE", ""))
    c = arm(emu, ex)
    for f in range(n):
        if keys == "tap":
            emu.touch = (50, 220) if f % 90 < 6 else None
            emu.step(None)
        else:
            emu.step(None if keys == "-" else keys)
        hit = emu.read(TRAPHIT)
        if hit:
            print(f"{os.path.basename(st)}: HIT function {hit - 4:#x} at frame {f}"); break
    else:
        print(f"{os.path.basename(st)}: {len(c)} candidates, none ran in {n} frames")


def sweep(runs, hits_file):
    """runs: [(state, frames, keys)]. Re-runs each until clean, adding every hit to hits_file."""
    import subprocess
    hits = [l.strip() for l in open(hits_file)] if os.path.exists(hits_file) else []
    for st, n, k in runs:
        while True:
            cmd = [sys.executable, __file__, st, str(n), k] + (["--exclude", ",".join(hits)] if hits else [])
            r = subprocess.run(cmd, capture_output=True, text=True).stdout.strip().splitlines()[-1]
            if "HIT" not in r:
                print(r); break
            hits.append(r.split("HIT function ")[1].split()[0])
            open(hits_file, "w").write("\n".join(hits) + "\n")
    print("hits:", len(hits))
