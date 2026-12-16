"""60 fps patches for Super Mario 3D Land EUR v1.0 (single source).
build("v0")   : frame interval 1 (logic every VBlank, 2x speed). Reference only.
build("real") : v0 + "real 60" rescale hooks (logic every VBlank at the original speed).
Caves live in the text padding after 0x3A1784 (zeros up to 0x3A2000); variables in the free tail
of the last bss page (bss ends 0x431058; VARS 0x431800..0x432000)."""
import os, sys, struct, math
sys.path.insert(0, os.path.dirname(__file__))
import sm

CAVE0, CAVE_END = 0x3A1790, 0x3A2000
VARS = 0x431800
HALF = 0x3F000000  # 0.5f


class Builder:
    def __init__(self):
        self.w = {}
        self.cave = CAVE0

    def put(self, addr, src):
        self.w.update(sm.assemble(addr, src))

    def hook(self, site, body, back=None, pool=""):
        """Replace the instruction at `site` with `b cave`; cave runs `body` then `b back`
        (default site+4). Returns the cave address."""
        back = site + 4 if back is None else back
        c = self.cave
        code = sm.assemble(c, body + f"\nb 0x{back:X}\n" + pool)
        self.w.update(code)
        self.cave = max(code) + 4
        assert self.cave <= CAVE_END, "cave full"
        self.put(site, f"b 0x{c:X}")
        return c


def build(variant="v0"):
    b = Builder()
    # Frame wait (0x1CEE50, object r4): present when VBlanks since last present >= [r4+0x5C] (2).
    b.put(0x1CEEB4, "mov r1, #1")
    b.put(0x1CEF6C, "mov r0, #1")
    if variant == "v0":
        return b.w
    # ANIM: nw4c-style frame controller update 0x2A36E8: frame(+0x38) + step(+0x40) at 0x2A370C
    # (`vadd.f32 s2, s1, s0`). Every skeletal/material anim, Mario's run rate included: step x0.5.
    b.hook(0x2A370C, "vldr s2, half\nvmul.f32 s2, s0, s2\nvadd.f32 s2, s1, s2",
           pool="half: .word 0x3F000000")
    # ANIM2: second frame controller 0x1D0A38 (frame +0xC, rate +0x10, vadd at 0x1D0AAC): rate x0.5.
    b.hook(0x1D0AAC, "vldr s2, half\nvmul.f32 s1, s1, s2\nvadd.f32 s0, s0, s1",
           pool="half: .word 0x3F000000")
    # ROOT: root update 0x3187BC (once per VBlank): VARS[0] += 1 -> parity for ODD gates.
    vars_ = f"vars: .word 0x{VARS:X}"
    b.hook(0x3187BC, "ldr ip, vars\npush {r0}\nldr r0, [ip]\nadd r0, r0, #1\nstr r0, [ip]\npop {r0}\n"
                     "push {r4, r5, r6, lr}", pool=vars_)
    # CLOCK: level clock (object +0x18 = frames left, 22 per displayed unit) is stepped by
    # bl 0x176AA0 at 0x3647C4: only on even VBlanks (ODD gate).
    b.hook(0x3647C4, "ldr ip, vars\nldr ip, [ip]\ntst ip, #1\nbleq 0x176AA0", pool=vars_)
    # MOVE: shared actor integrator 0x1EBCEC (trans += velocity, directly or through the collision
    # move 0x1EAF34). Velocities keep their per-30Hz-step units; each VBlank moves by half of it:
    # r5 = velocity -> pass a halved copy (VARS+0x10) at the three uses.
    hv = (f"ldr ip, hvbuf\nvldmia r5, {{s0, s1, s2}}\nvldr s3, half\nvmul.f32 s0, s0, s3\n"
          f"vmul.f32 s1, s1, s3\nvmul.f32 s2, s2, s3\nvstmia ip, {{s0, s1, s2}}\n")
    hpool = f"hvbuf: .word 0x{VARS + 0x10:X}\nhalf: .word 0x3F000000"
    b.hook(0x1EBD30, hv + "mov r2, ip", pool=hpool)
    b.hook(0x1EBD54, hv + "mov r2, ip", pool=hpool)
    b.hook(0x1EBD70, hv + "mov r1, ip", pool=hpool)
    # VADDG: helper 0x279E8C (velocity += gravity-dir * f, 92 callers): f x0.5 (per VBlank).
    b.hook(0x279EB8, "vldr s0, half\nvmul.f32 s0, s16, s0", pool="half: .word 0x3F000000")
    # VSCALE: helper 0x279E5C (velocity *= f, 66 callers): per-step friction 0<f<1 -> sqrt(f).
    b.hook(0x279E64, "vcmpe.f32 s0, #0\nvmrs APSR_nzcv, fpscr\nble 1f\nvldr s1, one\n"
                     "vcmpe.f32 s0, s1\nvmrs APSR_nzcv, fpscr\nvsqrtlt.f32 s0, s0\n1:\nvmov.f32 s16, s0",
           pool="one: .word 0x3F800000")
    # ADDV: addVelocity(vec) 0x279AC0 (vel += vec, shared): vec x0.5 (copy in VARS+0x20).
    b.hook(0x279AD8, "ldr ip, avbuf\nvldmia r4, {s0, s1, s2}\nvldr s3, half\nvmul.f32 s0, s0, s3\n"
                     "vmul.f32 s1, s1, s3\nvmul.f32 s2, s2, s3\nvstmia ip, {s0, s1, s2}\nmov r2, ip",
           pool=f"avbuf: .word 0x{VARS + 0x20:X}\nhalf: .word 0x3F000000")
    # WALK: shared ground-walk helper 0x18627C accelerates with vmla (0x27CCA0) at 0x186334:
    # accel x0.5 (Goomba and other walkers).
    b.hook(0x186334, "vldr s1, half\nvmul.f32 s0, s0, s1\nbl 0x27CCA0", pool="half: .word 0x3F000000")
    # JHOLD: Mario's jump hold (object [r4+8]: limit 5, count; 0x18FD44(o, held) counts while A is
    # held, release ends it). Count only on even VBlanks: the hold lasts 10 VBlanks as on 30 fps.
    b.hook(0x18E23C, "ldr ip, vars\nldr ip, [ip]\nand ip, ip, r1\ntst ip, #1\nbleq 0x18FD44", pool=vars_)
    # JCUT: releasing A early: while vy > 20.0 (literal at 0x18E280), vy *= [0x3EFB68]=0.88 per
    # step (0x18E29C). Threshold in Mario's halved units -> 10.0; 0.88 -> sqrt in real60.SQRT.
    b.hook(0x18E280, "ldr r1, ten", pool="ten: .word 0x41200000")
    # AIR: Mario's air control 0x18E3A8. Ramp f += (1-f)*t/[0x3EFB64](30), t = VBlanks in the air
    # now -> divisor x4; accel terms (max speed 14 * f / [0x3EFB60](4) at 0x18E4AC, second term at
    # 0x18E52C) are per-VBlank in half units with 14 already halved by the table -> divisor x2.
    # Measured: air X speed ramp within 2% of the original (ab60 w11, standing jump + stick).
    k1 = float(os.environ.get("AIR1", "2")); k2 = float(os.environ.get("AIR2", "2"))
    kr = float(os.environ.get("AIRR", "4"))
    fw = lambda x: f"0x{struct.unpack('<I', struct.pack('<f', x))[0]:X}"
    b.hook(0x18E3CC, "vldr s4, kr\nvmul.f32 s0, s0, s4\nvdiv.f32 s2, s3, s0", pool=f"kr: .word {fw(kr)}")
    b.hook(0x18E4AC, "vldr s4, k1\nvmul.f32 s0, s0, s4\nvdiv.f32 s20, s19, s0", pool=f"k1: .word {fw(k1)}")
    b.hook(0x18E52C, "vldr s4, k2\nvmul.f32 s0, s0, s4\nvdiv.f32 s19, s22, s0", pool=f"k2: .word {fw(k2)}")
    # RAIL: rail advance 0x260FC4 (coord [+0x1C] += +-speed [+0x20]; 6 callers incl. the rail
    # mover 0x2694A4 and the coin-chain mover 0x260E68): step x0.5 at 0x260FE0. The rail mover
    # 0x2694A4(actor, speed s0) also uses the speed for its end-of-rail correction: s16 x0.5 too.
    b.hook(0x260FE0, "vldr s2, half\nvmul.f32 s0, s0, s2\nvadd.f32 s0, s1, s0", pool="half: .word 0x3F000000")
    b.hook(0x2694B0, "vldr s16, half\nvmul.f32 s16, s0, s16", pool="half: .word 0x3F000000")
    # TREE: jump off a tree/pole 0x1779F8: velocity = normalize(away + 3*up) * 45.0 (literal
    # 0x177B58), in Mario's halved units -> 22.5.
    b.put(0x177B58, ".float 22.5")
    # Climbing a tree/pole 0x177BE8: height [+0x18] += 10.5 or 7.0 per step (literals 0x177D70/74,
    # picked by 0x26DB98; negated going down) -> x0.5.
    b.put(0x177D70, ".float 5.25\n.float 3.5")
    # Sliding down it 0x177370: speed [+0x20] = 17.0 (0x177508), then *0.99 per step (0x177514),
    # height -= speed -> 8.5 and sqrt(0.99).
    b.put(0x177508, ".float 8.5")
    b.put(0x177514, ".float %r" % math.sqrt(0.99))
    # Tightrope sway [+0x134] *= 0.85 per step (0x224478, literal 0x2244FC) -> sqrt(0.85).
    b.put(0x2244FC, ".float %r" % math.sqrt(0.85))
    # ROPE: Mario's launch off the tightrope 0x224500: velocity = side*5 + up*48 (+ dir*18 when
    # fast), literals 0x224850/54/58 in Mario's (halved) velocity units -> x0.5.
    b.put(0x224850, ".float 2.5\n.float 24.0\n.float 9.0")
    # NERVE: actor state machines (NerveKeeper, step at +0xC, ++ at 0x2506B4 after each execute)
    # now step every VBlank, so the raw step counts VBlanks. The 11 accessors (all `blx r1;
    # ldr r0,[r0,#0xC]` after getNerveKeeper) see the logical step raw>>1; equality tests
    # (isFirstStep, isStep, isIntervalStep) only match on even raw, so they fire once.
    c_div = b.cave
    b.w.update(sm.assemble(c_div, "ldr r0, [r0, #0xC]\nasr r0, r0, #1\nbx lr"))
    c_eq = c_div + 12
    b.w.update(sm.assemble(c_eq, "ldr r0, [r0, #0xC]\ntst r0, #1\nasreq r0, r0, #1\n"
                                 "mvnne r0, #0x80000000\nbx lr"))
    c_iv = c_eq + 20       # isIntervalStep 0x256B5C: odd raw -> return false
    b.w.update(sm.assemble(c_iv, "ldr r0, [r0, #0xC]\ntst r0, #1\nasreq r0, r0, #1\n"
                                 f"ldrne lr, ivf\nbx lr\nivf: .word 0x{c_iv + 24:X}\n"
                                 "mov r0, #0\npop {r4, pc}"))
    b.cave = c_iv + 32
    for site in (0x1D3000, 0x218558, 0x25D6DC, 0x26A930, 0x279A00, 0x27A610, 0x27D630, 0x27F354):
        b.put(site, f"bl 0x{c_div:X}")
    for site in (0x279D28, 0x27F524):
        b.put(site, f"bl 0x{c_eq:X}")
    b.put(0x256B6C, f"bl 0x{c_iv:X}")
    return b.w


if __name__ == "__main__":
    for a, v in sorted(build(sys.argv[1] if len(sys.argv) > 1 else "real").items()):
        print(f"{a:08X} {v:08X}")
