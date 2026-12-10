"""NOP-bisect: find which store instruction(s) write a value, a poor man's watchpoint.

Each test runs in a fresh process: load the state, NOP a subset of candidate instructions (code
writes only work right after load_state, before the JIT compiles the block; CRO code is written
through its heap alias), run, and ask a test function whether the effect is gone.

    .venv/bin/python games3ds/oras/notes/nopbisect.py <state> <cands.txt> <test.py> [frames]
cands.txt: one hex address per line (runtime addresses). test.py defines
`setup(emu)` (optional, called after the NOPs) and `check(emu, frames) -> bool` that runs the
emulator itself and returns True when the effect is still there.
Prints the minimal candidate(s) whose NOP removes the effect.
"""
import functools
import os
import runpy
import subprocess
import sys

print = functools.partial(print, flush=True)
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
CRO_LO, CRO_HI = 0x006F3000, 0x00815000
NOP = 0xE320F000
TIMEOUT = 75  # seconds per test


def child(state, test, frames, addrs, extra):
    sys.path.insert(0, os.path.join(ROOT, "games3ds", "tools"))
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    from emu3ds import Emu3DS
    emu = Emu3DS(os.path.join(ROOT, "roms", "Pokemon Omega Ruby.3ds"))
    emu.run(1)
    emu.load_state(state)
    # CRO heap alias: find it by matching the CRO's first code page in the heap scan cache
    alias = cro_alias(emu)
    for a in addrs:
        emu.write(a + alias if CRO_LO <= a < CRO_HI else a, NOP, 4)
    t = runpy.run_path(test)
    if "setup" in t:
        t["setup"](emu)
    print("RESULT", int(bool(t["check"](emu, frames))))


def cro_alias(emu, addr=0x0076A000):
    """Offset to add to a CRO address to reach its heap alias (code writes must go there). Field CRO in
    field.st/town.st: 0x080BB000 - 0x0076A000. Otherwise found by matching the CRO page at `addr`
    against every heap page (cached per process)."""
    off = 0x080BB000 - 0x0076A000
    page = emu.read_bytes(addr & ~0xFFF, 0x1000)
    if emu.host(addr + off) and emu.read_bytes((addr & ~0xFFF) + off, 0x1000) == page:
        return off
    for v in range(0x08000000, 0x10000000, 0x1000):
        if emu.host(v) and emu.read_bytes(v, 0x1000) == page:
            return v - (addr & ~0xFFF)
    raise SystemExit("CRO heap alias not found")


def run(state, test, frames, addrs):
    try:
        r = subprocess.run([sys.executable, __file__, "--child", state, test, str(frames),
                            ",".join(f"{a:x}" for a in addrs)], capture_output=True, text=True,
                           timeout=TIMEOUT)
    except subprocess.TimeoutExpired:  # a crashed guest emulates very slowly
        return None
    line = [l for l in r.stdout.splitlines() if l.startswith("RESULT")]
    return None if not line else line[0].endswith("1")


if __name__ == "__main__":
    if sys.argv[1] == "--child":
        child(sys.argv[2], sys.argv[3], int(sys.argv[4]),
              [int(x, 16) for x in sys.argv[5].split(",") if x], None)
        sys.exit()
    state, cands, test = sys.argv[1:4]
    frames = int(sys.argv[4]) if len(sys.argv) > 4 else 300
    c = [int(l.split()[0], 16) for l in open(cands) if l.strip()]
    print(f"{len(c)} candidates; baseline (no NOP) effect present: {run(state, test, frames, [])}")
    # Chunks of ~CHUNK tested 3 at a time; a chunk whose NOP removes the effect is halved down to
    # single instructions; a chunk that crashes the game is halved too (NOPs in it hit live code
    # paths); single crashing instructions are reported and skipped.
    from concurrent.futures import ThreadPoolExecutor
    CHUNK = int(os.environ.get("CHUNK", "64"))
    todo = [c[i:i + CHUNK] for i in range(0, len(c), CHUNK)]
    found, crash = [], []
    with ThreadPoolExecutor(3) as ex:
        while todo:
            batch, todo = todo[:3], todo[3:]
            for ch, res in zip(batch, ex.map(lambda ch: run(state, test, frames, ch), batch)):
                tag = "kept" if res else "GONE" if res is False else "CRASH"
                print(f"  NOP {len(ch)} ({ch[0]:x}..{ch[-1]:x}): {tag}")
                if res is True:
                    continue
                if len(ch) == 1:
                    (found if res is False else crash).append(ch[0])
                else:
                    todo = [ch[:len(ch) // 2], ch[len(ch) // 2:]] + todo
    print("CRASHING", " ".join(f"{a:08X}" for a in crash))
    print("FOUND", " ".join(f"{a:08X}" for a in found))
