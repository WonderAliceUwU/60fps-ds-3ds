"""Real-60 prototype (logic every VBlank) on the bench: patch60 v0 (frame interval 1) + a rescale of
Mario's constant table (data, 0x3EFAB8..0x3EFF40) so per-VBlank physics match the original per-second.
  velocity-like x0.5, acceleration-like (per step^2) x0.25, frame counts x2.
Usage: real60.py <state> <orig|real|real_st> "<steps>"   -> per VBlank Mario X/Y/vx/vy, step counter."""
import os, sys, struct
sys.path.insert(0, os.path.dirname(__file__))
import sm, patch60

P, V = 0x17066458, 0x1706647C   # Mario pos / velocity in 1-1 (w11)
VEL = [0x3EFB18, 0x3EFB50, 0x3EFB54, 0x3EFB58, 0x3EFB74, 0x3EFBDC, 0x3EFC4C, 0x3EFEB4,
       0x3EFB1C, 0x3EFB34, 0x3EFB38,   # + run speed 22 (Y) and two more 22s read while running
       0x3EFC40, 0x3EFC54,   # wall slide: fall cap 32 (0x1751E4), side speed cap 10 (0x174D80)
       0x3EFC44]   # wall jump horizontal speed 15
ACC = [0x3EFAF4, 0x3EFBC0, 0x3EFBD0, 0x3EFBE0, 0x3EFC18, 0x3EFC48, 0x3EFECC, 0x3EFED0,
       0x3EFC3C]   # wall slide gravity 2.4 (0x175190)
FRM = []   # 0x3EFF38 (getter +0x78) is NOT the jump hold (that is patch60 JHOLD); env FRM adds entries


# Integer divisors (x4): air control 0x18E3A8: ramp f += (1-f)*t/[0x3EFB64]=30 with t counting
# VBlanks now; accel = 14*f/[0x3EFB60]=4 (and the 0.35 drag term) in per-VBlank velocity units.
INTMUL = [(0x3EFB30, 2),   # run ramp: v += 22/60 per step (0x1A42E8)
          (0x3EFB40, 2), (0x3EFB44, 2),   # run counter [r4+0x34] up to 15, ratio count/3 (0x1A3AC0)
          (0x3EFB24, 2)]   # run frame threshold 5 (0x1A4028)
SQRT = [0x3EFB68]   # per-step multipliers -> sqrt: 0.88 = short-hop cut (0x18E29C)


def apply_table(emu, vel=VEL, acc=ACC, frm=None):
    if frm is None:
        extra = os.environ.get("FRM")
        frm = FRM + ([int(x, 16) for x in extra.split(",")] if extra else [])
    for a in vel:
        emu.write(a, struct.unpack("<I", struct.pack("<f", emu.read(a, "f32") * 0.5))[0], 4)
    for a in acc:
        emu.write(a, struct.unpack("<I", struct.pack("<f", emu.read(a, "f32") * 0.25))[0], 4)
    for a in frm:
        emu.write(a, emu.read(a) * 2, 4)
    for a in SQRT + [int(x, 16) for x in os.environ.get("SQRT", "").split(",") if x]:
        emu.write(a, struct.unpack("<I", struct.pack("<f", emu.read(a, "f32") ** 0.5))[0], 4)
    for a, k in INTMUL + [(int(x.split("*")[0], 16), int(x.split("*")[1]))
                          for x in os.environ.get("MUL", "").split(",") if x]:
        emu.write(a, emu.read(a) * k, 4)


def make(st, mode):
    path = os.path.join(sm.STATES, st + ".st")
    if mode == "orig":
        return sm.make_emu(path)
    emu = sm.make_patched(patch60.build(os.environ.get("VAR", "real")), path)
    if mode == "real_st":            # state already made in "real" (table scaled before level load)
        return emu
    apply_table(emu)
    return emu


if __name__ == "__main__":
    st, mode, script = sys.argv[1], sys.argv[2], sys.argv[3]
    emu = make(st, mode)
    pre = os.environ.get("PRE")      # e.g. from w1map: enter 1-1 first (logic at 60 in "real")
    if pre:
        for step in pre.split():
            k, f = step.rsplit(":", 1)
            emu.run(int(f), keys=None if k == "w" else k)
        if os.environ.get("SAVE"):
            emu.save_state(os.path.join(sm.STATES, os.environ["SAVE"] + ".st"))
    n = 0
    for step in script.split():
        k, f = step.rsplit(":", 1)
        if k.startswith("S="):
            emu.stick = tuple(map(float, k[2:].split(","))); k = "w"
        for _ in range(int(f)):
            emu.step(None if k == "w" else k)
            n += 1
            print("%4d %10.3f %10.3f %8.3f %8.3f" % (n, emu.read(P, "f32"), emu.read(P + 4, "f32"),
                                                   emu.read(V, "f32"), emu.read(V + 4, "f32")))
        emu.stick = None
