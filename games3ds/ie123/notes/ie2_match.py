"""IE2 matches at real 60 Hz logic: port of patch60's IE1 LIVE60 / DUEL / THINK / banner work to ina_main2.cro.

Same design as IE1 (see patch60.py and GAME.md "sixth/seventh session"): the IE2 match logic 0xAA6200 runs
every VBlank in live play (state 4) and in duels (state 11); FLAG (code.bin gate) is set by those branches,
LPAR flips on each 60 Hz update, DEC is 1 on exactly one update per 2 VBlanks, and per-update timers, rolls
and steps use DEC or are halved. FLAG/LPAR/DEC live in code.bin bss and are shared with IE1 (one game runs at
a time); IE2 keeps its own SCALE copy (SCALE2).

Caves go into blocks freed inside ina_main2 by compact.py (CRO 2 instance), hooked only from ina_main2
(it is mapped only while IE2 runs, at 0x9EC000, overlapping IE1's range: never apply both to one state).

    from ie2_match import apply; apply(emu)    # bench, IE2 state, right after load_state (field words too)
    ie2_match.py                                # list words
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import patch60 as P  # noqa: E402
from hook import assemble, branch  # noqa: E402

M2 = (0x009EC000, 0x00C8B000)
MGR = 0x0857FAF8                # IE2 match manager
FLAG, LPAR, DEC = P.FLAG, P.LPAR, P.DEC
SCALE2 = P.FLAG + 0x18          # IE2: original move step (mgr+0x11904) and ball dt (mgr+0x11908), 0 until seen
ON = os.environ.get("IE_IE2MATCH", "1") == "1"

# name: (hook address, original word, how, cave source)
HOOKS = {
    # live play: end of the live branch of 0xAA6200 (nop at 0xAA6750, then nop, `b 0xAA6784` = `mov r0, r4`).
    # duel: state 11 -> 0xAA6358 `mov r0, r4` (then `bl 0xB21A94`, the whole duel). Both: FLAG = 2, LPAR flips.
    "LIVE": (0xAA6750, 0xE320F000, "bl", f"""
        ldr ip, =0x{FLAG:X}
        ldr r0, [ip, #4]
        eor r0, r0, #1
        str r0, [ip, #4]
        mov r0, #2
        str r0, [ip]
        mov r0, r4
        bx lr
        .ltorg"""),
    # 0xAA6200, first call of every match update (`bl 0xB20774`, r0 = proc): DEC for this update, and the
    # move step / ball dt for it (halved on 60 Hz updates, originals kept in SCALE2), like IE1's DEC.
    "DEC": (0xAA621C, 0xEB01E954, "bl", f"""
        push {{r0, r1, r2, r3}}
        ldr ip, =0x{FLAG:X}
        ldr r0, [ip]
        cmp r0, #0
        ldrne r1, [ip, #4]
        moveq r1, #1
        str r1, [ip, #8]
        ldr r3, =0x{MGR + 0x11904:X}
        add ip, ip, #0x18
        ldr r1, [ip]
        cmp r1, #0
        ldreq r1, [r3]
        streq r1, [ip]
        cmp r0, #0
        asrne r1, r1, #1
        str r1, [r3]
        ldr r1, [ip, #4]
        cmp r1, #0
        ldreq r1, [r3, #4]
        streq r1, [ip, #4]
        cmp r0, #0
        asrne r1, r1, #1
        str r1, [r3, #4]
        ldr r3, =0x{MGR:X}
        ldr r3, [r3, #0xB7C]
        cmp r3, #0
        strne r1, [r3, #8]
        pop {{r0, r1, r2, r3}}
        b 0xB20774
        .ltorg"""),
    # 0xAA6200 live play: clock tick 0xB05D78(mgr, 0) on DEC updates only
    "TICK": (0xAA627C, 0xEB017EBD, "bl", f"""
        ldr ip, =0x{DEC:X}
        ldr ip, [ip]
        cmp ip, #0
        bxeq lr
        b 0xB05D78
        .ltorg"""),
    # match process 0xB25F64, live play: tail call 0xB05F10(mgr, 1) = per-player countdowns (IE1 0xA9B890)
    "TAIL": (0xB25FFC, 0xEAFF7FC3, "b", f"""
        ldr ip, =0x{DEC:X}
        ldr ip, [ip]
        cmp ip, #0
        bne 0xB05F10
        bx lr
        .ltorg"""),
}
ENTRIES = {
    "DUEL": (0xAA6358, 0xE1A00004, "bl", "LIVE", 0),
}
# per-update calls run on DEC updates only (return 0 otherwise): name: (call site, original word, function)
DEC_CALLS = {
    # match process: 2D banner/text layer manager 0xAE4ED0(0x8571DF0, 0) (IE1 R_B4DD38)
    "R_BANNER": (0xB25FA4, 0xEBFEFBC9, 0xAE4ED0),
}
# per-update timers: name: (address, original word, condition, instruction using ip = DEC)
DEC_SITES = {
    "T_P100": (0x9F71CC, 0xC2430001, "gt", "sub r0, r3, ip"),   # [[player+0xEC]+0x20] timer (IE1 player+0x100), in 0x9F6F10
    "T_P108": (0x9F8B84, 0xE2411001, "", "sub r1, r1, ip"),     # [[player+0xEC]+0x28] give-up countdown, steering 0x9F85E0
    "T_STAM": (0xB02510, 0xE2800001, "", "add r0, r0, ip"),     # stamina recovery counter, 0xB024D0
    "T_P115": (0xA0782C, 0xE2811001, "", "add r1, r1, ip"),     # state-9 phase [[player+0xEC]+0x2D], 0xA076F8
    "T_M572": (0xAC795C, 0xE2411001, "", "sub r1, r1, ip"),     # manager update 0xAC77F8: mgr+0x1187C timeout
    "T_DRIB": (0x9FAB18, 0xE2800001, "", "add r0, r0, ip"),     # dribble phase
}
# manager update 0xAC77F8, AI think section 0xAC7C8C-0xAC7D30 (IE1 THINK): only on DEC updates; mgr+0xB94 then
# counts DEC updates (threshold 10 at 0xAC7D08 unchanged)
HOOKS["THINK"] = (0xAC7C8C, 0xE2847C0B, "bl", f"""
        add r7, r4, #0xB00
        ldr ip, =0x{DEC:X}
        ldr ip, [ip]
        cmp ip, #0
        bxne lr
        b 0xAC7D30
        .ltorg""")
# static words (IE1 LIVE_STEP2)
WORDS = {
    0xA09190: (0x266, 0x133),            # literal: accel per update 0.15 -> 0.075
    0x9F90A8: (0x266, 0x133),            # literal: steering accel floor, same
    0xA0F6D8: (0xE3A0107B, 0xE3A0103D),  # braking M*0x7B -> M*0x3D per update
    0x9F8E00: (0xE0818081, 0xE04881C8),  # sharp turn: speed*0.75 -> speed*0.875 per update
    0x9F8E0C: (0xC2811B01, 0xC2811C02),  # sharp turn heading +0x71C -> +0x390 per update
    0x9F8E10: (0xC2811FC7, 0xC2811E19),
    0x9F8E14: (0xD2811B3E, 0xD2811B3F),  # and -0x71C -> -0x390
    0x9F8E18: (0xD28110E4, 0xD2811070),
    0xBF49D0: (0xE2400B02, 0xE2400B01),  # rolling ball: speed -= 0x800 -> 0x400 per update
    0xBF4A94: (0xE08002C2, 0xE0800342),  # ball spin += speed>>5 -> >>6
    0xA07190: (0xE351001E, 0xE351003D),  # AI cycle of 31 updates -> 62
}
for _n, (_a, _o, _f) in DEC_CALLS.items():
    HOOKS[_n] = (_a, _o, "bl", f"""
        ldr ip, =0x{DEC:X}
        ldr ip, [ip]
        cmp ip, #0
        moveq r0, #0
        bxeq lr
        b 0x{_f:X}
        .ltorg""")


# IE2 special-move 3D cutscenes: update method 0xB2F82C of iz2_CMainPlayScreenEvent3D (vtable 0xC16E8C +0x1C),
# same shape as IE1's 0xB8E0A4 (see patch60 REWRITES["EVENT3D"]): its tail 0xB2F8E0-0xB2F930 is rewritten in
# place, the gate opens only while anim entry 0 plays (speed != 0), and the clock tick 0xB05D78 runs every other
# update. r5 = 0x08566188 (event anim manager), literals: 0x0857FAF8 at 0xB2F958, 0x08573324 at 0xB2F940.
REWRITES = {
    "EVENT3D": (0xB2F8E0, [0xE320F000, 0xEBFE4313, 0xE59F0068, 0xE320F000, 0xEBFF6762, 0xE3500000, 0xE320F000,
                           0x1A00000C, 0xE59F0038, 0xEBFF92A5, 0xE2401A01, 0xE2511011, 0x1A000003, 0xE8BD4070,
                           0xE3A01001, 0xE59F0034, 0xEAFF5914, 0xE8BD4070, 0xE3A01000, 0xE59F0024, 0xEAFF5910], """
        bl 0xAC0538
        ldr r0, [pc, #0x6C]
        bl 0xB09680
        cmp r0, #0
        bne 0xB2F934
        ldr r1, [r5]
        ldr r1, [r1, #0xC]
        cmp r1, #0
        ldrne r1, [r1, #0x10]
        cmpne r1, #0
        ldrne r1, [r1, #0x948]
        bl {CAVE_EVENT3D}
        bne 0xB2F934
        ldr r0, [pc, #0x24]
        bl 0xB143A0
        sub r1, r0, #0x1000
        subs r1, r1, #0x11
        moveq r1, #1
        movne r1, #0
        ldr r0, [pc, #0x24]
        bl 0xB05D78"""),
}


def event3d_cave():
    """patch60's EVENT3D cave in code.bin (GATE cave + 0x2C)."""
    _, hooks, _ = P.layout()
    a, _, w = hooks["GATE"]
    off = (w & 0xFFFFFF) - ((w & 0x800000) << 1)
    return a + 8 + off * 4 + P.CAVE_OFFSETS["EVENT3D"][1]


_C2 = None


def _compact():
    global _C2
    if _C2 is None:
        import compact
        _C2 = compact.load(2)
    return _C2


_BLOCKS = []


def cro_blocks():
    if not _BLOCKS:
        C = _compact()
        fs = [f for f in C.funcs() if f < C.THI] + [C.THI]
        for lo, hi in zip(fs, fs[1:]):
            try:
                _, free = C.compact(lo, hi)
            except Exception:
                continue
            _BLOCKS.extend([a, b, lo, hi] for a, b in free if b - a >= 16)
        _BLOCKS.sort(key=lambda b: b[1] - b[0])
    return _BLOCKS


def hooks_all():
    h = dict(HOOKS)
    for n, (a, o, c, i) in DEC_SITES.items():
        h[n] = (a, o, "bl" + c, f"""
        ldr ip, =0x{DEC:X}
        ldr ip, [ip]
        {i}
        bx lr
        .ltorg""")
    return h


def _cached(name, fn):
    """fn() -> {addr: (orig, new)}, cached in out/ie123/ie2_match.<name>.json, keyed by the sources' mtimes
    (patch60's IE1 compaction takes minutes, IE2's ~30 s)."""
    import json
    here = os.path.dirname(os.path.abspath(__file__))
    key = "|".join(f"{os.path.getmtime(os.path.join(here, f))}" for f in
                   ("ie2_match.py", "ie2_field.py", "compact.py", "patch60.py", "hook.py"))
    key += "|" + os.environ.get("IE2_ONLY", "") + "|" + str(ON) + "|" + str(P.LIVE60)
    cache = os.path.join(here, "..", "..", "..", "out", "ie123", f"ie2_match.{name}.json")
    try:
        c = json.load(open(cache))
        if c["key"] == key:
            return {int(a): tuple(v) for a, v in c["p"].items()}
    except (OSError, ValueError, KeyError):
        pass
    p = fn()
    json.dump({"key": key, "p": p}, open(cache, "w"))
    return p


def patches():
    """-> {addr: (orig, new)} inside ina_main2 (match only)."""
    return _cached("cro", _patches) if ON else {}


def bench_patches():
    """-> every word for an IE2 bench state: patch60's code.bin part, ie2_field, and the match words."""
    def f():
        import ie2_field
        p = ie2_field.code_patches()
        p.update(ie2_field.cro_patches())
        p.update(patches())
        return p
    return _cached("bench", f)


def _patches():
    only = set(filter(None, os.environ.get("IE2_ONLY", "").split(",")))   # bisect: only these hooks/words groups
    C = _compact()
    hooks = hooks_all()
    if only:
        hooks = {k: v for k, v in hooks.items() if k in only}
        globals()["ENTRIES"] = {k: v for k, v in ENTRIES.items() if v[3] in hooks}
    pinned = ([a for a, *_ in hooks.values()] + [a for a, *_ in ENTRIES.values()] + list(WORDS)
              + [a + 4 * i for a, o, _ in REWRITES.values() for i in range(len(o))])
    taken, used, start, p = set(), set(), {}, {}
    for name, (addr, orig, how, src) in hooks.items():
        for blk in cro_blocks():
            if blk[0] in taken or (blk[2], blk[3]) in used or any(blk[2] <= x < blk[3] for x in pinned):
                continue
            words = assemble(blk[0], src)
            if max(words) + 4 <= blk[1]:
                taken.add(blk[0])
                used.add((blk[2], blk[3]))
                break
        else:
            raise SystemExit(f"no room for IE2 cave {name}")
        start[name] = blk[0]
        for a, w in words.items():
            p[a] = (None, w)
        p[addr] = (orig, branch(P.OPS[how], addr, blk[0]))
    for name, (addr, orig, how, cave, off) in ENTRIES.items():
        p[addr] = (orig, branch(P.OPS[how], addr, start[cave] + off))
    comp = {}
    for lo, hi in used:
        comp.update(C.compact(lo, hi)[0])
    for a, v in p.items():
        if v[0] is None:
            comp_o = comp.get(a, (C.w(a), None))[0]
            p[a] = (comp_o, v[1])
    for a, v in comp.items():
        p.setdefault(a, v)
    if not only or "WORDS" in only:
        p.update(WORDS)
    cave = event3d_cave()
    for name, (addr, origs, src) in REWRITES.items():
        if only and name not in only:
            continue
        words = assemble(addr, src.format(CAVE_EVENT3D=f"0x{cave:X}"))
        assert len(words) == len(origs), f"rewrite {name}: {len(words)} words"
        for i, o in enumerate(origs):
            p[addr + 4 * i] = (o, words[addr + 4 * i])
    return p


def apply(emu, check=True):
    """Bench: IE2 field + match words (and patch60's code.bin part), right after loading an IE2 state."""
    p = bench_patches()
    if check:
        bad = [f"{a:08X}" for a, (o, _) in p.items() if o and emu.read(a) != o]
        assert not bad, "unexpected original words at " + " ".join(bad[:20])
    for a, (_, n) in p.items():
        emu.write(a, n, 4)
    emu.write(P.FLAG, 0, 4)


if __name__ == "__main__":
    for a, (o, n) in sorted(patches().items()):
        print(f"{a:08X} {o:08X} -> {n:08X}")
