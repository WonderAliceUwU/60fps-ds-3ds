"""IE2 open field at 60 fps: port of the IE1 field fix (patch60.py v0) to ina_main2.cro.

ina_main2.cro (IE2, both versions) maps at 0x009EC000 (0x29F000 bytes, so it overlaps IE1's
0x00A89000 range: IE1 and IE2 words must never be applied to the same state or CRO file).
Same DS engine as IE1; the three IE1 sites were found by instruction pattern:

    IE1 (ina_main1)                          IE2 (ina_main2)
    0xC18BE4 main loop `bhi` (delta <= 1)     0xBF3DE4-4 = 0xBF3DE0   (delta word 0x08566468)
    0xAD90FC field steps `movgt r0,#2`        0xA4366C                (steps at field+0x18E8)
    0xAD87FC/0xAD8800 walk cap                0xA432B4/0xA432B8 (same walk function shape)
                                              0xA42A50/0xA42A54 (second walk path, IE2 only)

The FIELD hook branches from ina_main2 straight to patch60's existing FIELD cave in code.bin
(steps = 1, FLAG = 2); the code.bin GATE does the rest. No new cave space.

    from ie2_field import apply; apply(emu)        # bench, IE2 state, right after load_state
    ie2_field.py                                   # list words
    ie2_field.py pace <state> <frames> <keys|-> [--old] [--orig]   # new images per VBlank
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import patch60 as P  # noqa: E402

M2 = (0x009EC000, 0x00C8B000)   # ina_main2.cro as mapped (file offset = address - 0x9EC000)
DELTA2 = 0x08566468             # ina_main2 engine delta (VBlanks since the last main-loop update)

# address: (original, new)
WORDS = {
    0xBF3DE0: (0x8A000045, 0xEA000045),  # main loop: allow delta = 1 (bhi -> b)
    0xA432B4: (0xE1560000, 0xE15600C0),  # field walk: cmp r6, r0    -> cmp r6, r0, asr #1
    0xA432B8: (0xC1A06000, 0xC1A060C0),  # field walk: movgt r6, r0  -> movgt r6, r0, asr #1
    0xA42A50: (0xE1560000, 0xE15600C0),  # second walk path, same cap
    0xA42A54: (0xC1A06000, 0xC1A060C0),
    # Actor move check 0xAE3350: after a colliding (sliding) step, a step shorter than [field+0x14] counts as
    # "stuck" (returns 4) and the scripted walk 0xA42A00 ends at once; 0xC8/0x5DC thresholds likewise. Steps are
    # 1 instead of 2 at 60, so the measured step length is doubled before the compares (it is used for nothing
    # else). Without it, event walkers whose first step slides stay where they were (session 12, slot 03).
    0xAE34D8: (0xE35B0000, 0xE1A00080),  # cmp fp, #0  -> lsl r0, r0, #1   (r0 = step length from 0xAE3140)
    0xAE34DC: (0xE320F000, 0xE35B0000),  # nop         -> cmp fp, #0
}
FIELD_HOOK = 0xA4366C                    # field update: [field+0x18E8] = delta > 0 ? 2 : 0
FIELD_ORIG = 0xC3A00002


def field_cave():
    """Address of patch60's FIELD cave in code.bin (from the IE1 hook word)."""
    _, hooks, _ = P.layout()
    a, _, w = hooks["FIELD"]
    off = w & 0xFFFFFF
    off -= (off & 0x800000) << 1
    return a + 8 + off * 4


def cro_patches():
    """-> {addr: (orig, new)} inside ina_main2."""
    p = dict(WORDS)
    p[FIELD_HOOK] = (FIELD_ORIG, P.branch(P.OPS["blgt"], FIELD_HOOK, field_cave()))
    return p


def code_patches():
    """-> patch60's code.bin words only (caves + GATE), without any CRO word."""
    lo1, hi1 = P.M1
    return {a: v for a, v in P.patches().items()
            if not (lo1 <= a < hi1 or M2[0] <= a < M2[1])}


def apply(emu, check=True):
    """Bench: code.bin part of patch60 + the IE2 words, right after loading an IE2 state."""
    p = code_patches()
    p.update(cro_patches())
    if check:
        bad = [f"{a:08X}" for a, (o, _) in p.items() if o and emu.read(a) != o]
        assert not bad, "unexpected original words at " + " ".join(bad)
    for a, (_, n) in p.items():
        emu.write(a, n, 4)
    emu.write(P.FLAG, 0, 4)


def pace(argv):
    from ie import make_emu, screens
    a = [x for x in argv if not x.startswith("--")]
    st, n, keys = a[0], int(a[1]), (None if a[2] == "-" else a[2])
    emu = make_emu(st, new3ds="--old" not in argv)
    if "--orig" not in argv:
        apply(emu)
    prev, t, b = screens(emu), "", ""
    for _ in range(n):
        emu.step(keys)
        cur = screens(emu)
        t += "1" if cur[0] != prev[0] else "0"
        b += "1" if cur[1] != prev[1] else "0"
        prev = cur
    for i in range(0, n, 60):
        print(f"{i:4d} top {t[i:i+60].count('1'):2d}  bot {b[i:i+60]} {b[i:i+60].count('1'):2d}")


if __name__ == "__main__":
    if sys.argv[1:2] == ["pace"]:
        pace(sys.argv[2:])
    else:
        for a, (o, n) in sorted(cro_patches().items()):
            print(f"{a:08X} {o:08X} -> {n:08X}")
