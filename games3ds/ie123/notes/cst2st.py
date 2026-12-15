"""Turn an Azahar .cst saved on the Retroid with ANY build of the mod active into a clean bench state.

    .venv/bin/python games3ds/ie123/notes/cst2st.py <in.cst> <out.st> [--game 1|2] [--frames n] [--match]

The mod build that was installed when the state was saved does not need to be known: code.bin's text and
rodata in RAM are compared with out/ie123/code.bin, and the game CRO's mapped range with a dump of the same
range from a clean bench state (ina_main2: `states/ie2_ko.st`, ina_main1: `states/walk.st`; made once into
out/ie123/<cro>.ref.bin). Every differing word is reported (count and address ranges, so it tells whether the
state was saved with the mod) and written back to the original. The gate's bss words (FLAG .. FLAG+0x34) are
zeroed (with --match, for a state saved in an IE2 match, the match scale is restored from SCALE2 first). Then it runs --frames VBlanks (default 2) and saves
<out.st>: a normal bench state; patched runs use `apply()` as usual. All writes go before the first run()
after load_state, so no stale JIT block is involved.
"""
import os, subprocess, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import patch60 as P  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
OUT = os.path.join(ROOT, "out", "ie123")
opt = lambda k, d=None: sys.argv[sys.argv.index(k) + 1] if k in sys.argv else d  # noqa: E731
GAME = opt("--game", "2")
CRO = {"1": ("ina_main1", P.M1, "walk.st", True), "2": ("ina_main2", (0x009EC000, 0x00C8B000), "ie2_ko.st", False)}[GAME]
REF = os.path.join(OUT, CRO[0] + ".ref.bin")
CODE = (0x00100000, 0x00299000)          # code.bin text + rodata (read-only at run time)


def dump(emu, lo, hi):
    out = bytearray()
    for a in range(lo, hi, 0x1000):
        try:
            out += emu.read_bytes(a, min(0x1000, hi - a))
        except ValueError:          # end of the mapped CRO
            break
    return bytes(out)


def ranges(addrs):
    out, start, prev = [], None, None
    for a in sorted(addrs):
        if start is None or a != prev + 4:
            if start is not None:
                out.append((start, prev))
            start = a
        prev = a
    if start is not None:
        out.append((start, prev))
    return " ".join(f"{s:X}" + (f"-{e:X}" if e != s else "") for s, e in out[:12]) + (" ..." if len(out) > 12 else "")


def main():
    if "--dump-ref" in sys.argv:
        from ie import make_emu
        emu = make_emu(os.path.join(ROOT, "games3ds", "ie123", "states", CRO[2]), new3ds=not CRO[3])
        data = dump(emu, *CRO[1])
        open(REF, "wb").write(data)
        return
    if not os.path.exists(REF):
        subprocess.run([sys.executable, __file__, "--dump-ref", "--game", GAME], check=True)
    vals = {opt("--game"), opt("--frames")}
    args = [a for a in sys.argv[1:] if not a.startswith("--") and a not in vals]
    cst, dst = args[:2]
    frames = int(opt("--frames", "2"))
    code = open(os.path.join(OUT, "code.bin"), "rb").read()
    ref = open(REF, "rb").read()
    from ie import make_emu
    emu = make_emu(cst)
    fixes = {}
    for (lo, hi), orig, name in ((CODE, code, "code.bin"), (CRO[1], ref, CRO[0])):
        hi = min(hi, lo + len(orig))
        mem = dump(emu, lo, hi)
        diff = [lo + o for o in range(0, hi - lo, 4) if mem[o:o + 4] != orig[o:o + 4]]
        print(f"{name}: {len(diff)} words differ from the original: {ranges(diff)}")
        for a in diff:
            fixes[a] = int.from_bytes(orig[a - lo:a - lo + 4], "little")
    s2 = P.FLAG + 0x18                       # IE2 SCALE2: original move step / ball dt saved by the live cave
    if GAME == "2" and "--match" in sys.argv and emu.read(s2):
        import ie2_match
        emu.write(ie2_match.MGR + 0x11904, emu.read(s2), 4)
        emu.write(ie2_match.MGR + 0x11908, emu.read(s2 + 4), 4)
        print("match scale restored from SCALE2")
    for a, w in fixes.items():
        emu.write(a, w, 4)
    for k in range(0, 0x34, 4):
        emu.write(P.FLAG + k, 0, 4)
    emu.run(frames)
    emu.save_state(dst)
    print("saved", dst)


if __name__ == "__main__":
    main()
