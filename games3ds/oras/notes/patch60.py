"""Field 60 fps patch for Pokemon Omega Ruby v1.0 (work in progress): the code words to write.

Two caves in the zero padding at the end of code.bin's text segment (0x00579604-0x0057A000,
mapped executable), each active only while the engine runs in 60 Hz mode ([0x08C650C1] == 0):
  CAVE_DUR  StartMove (field CRO 0x00775084) stores the tile-step duration: x2 in 60 Hz, so the
            player/NPC per-update step 18/dur is halved.
            Hook: 0x007750A0 `strh r2,[r4,#0x10]` -> `bl CAVE_DUR`.
  CAVE_ANIM nw::anim SetStepFrame (code.bin 0x003C15C4, step float in s0, stored at anim+0x20):
            x0.5 in 60 Hz. Hook: the field CRO's import thunk at 0x006F4E90
            (`ldr pc,[pc,#-4]` + word 0x003C15C4): the word at 0x006F4E94 -> CAVE_ANIM, so only
            calls from the field CRO are scaled (12 call sites), not battle/menu ones.

  CAVE_MOVE free-movement speed (circle pad walk/run...): code.bin MoveActor 0x004DDBF8 takes the
            per-update speed in s0 (walk = stick factor * 18/7, clamped to 1.0..18/7, from
            0x004E2A94): x0.5 in 60 Hz. Hook: its first instruction `push {r4-fp,lr}` ->
            `b CAVE_MOVE`; the cave re-does the push and jumps back to 0x004DDBFC.

    patches() -> {address: u32}   (CRO addresses are runtime ones; the CRO is loaded at 0x006F3000)
    cheat() -> Gateway cheat text for Azahar (cheats.txt entry)
    .venv/bin/python games3ds/oras/notes/patch60.py [--cheat]   # prints the words or the cheat
"""
import os
import subprocess
import tempfile

BIN = "/opt/homebrew/bin/arm-none-eabi-"
FLAG = 0x08C650C1          # sys+0xD: 1 = 30 Hz, 0 = 60 Hz
SET_STEP = 0x003C15C4      # nw::anim SetStepFrame(anim, float)
CAVE_DUR = 0x00579610
CAVE_ANIM = 0x00579640
CAVE_MOVE = 0x00579680
MOVE_ACTOR = 0x004DDBF8    # push {r4, r5, r6, r7, r8, sb, sl, fp, lr}
HOOK_DUR = 0x007750A0      # strh r2,[r4,#0x10] in StartMove
THUNK_WORD = 0x006F4E94    # target word of the CRO thunk for SetStepFrame
ORIG = {HOOK_DUR: 0xE1C421B0, THUNK_WORD: SET_STEP, MOVE_ACTOR: 0xE92D4FF0}

SRC_DUR = f"""
    ldr   ip, =0x{FLAG:08X}
    ldrb  ip, [ip]
    cmp   ip, #0
    lsleq r2, r2, #1
    strh  r2, [r4, #0x10]
    bx    lr
    .pool
"""
SRC_ANIM = f"""
    ldr   ip, =0x{FLAG:08X}
    ldrb  ip, [ip]
    cmp   ip, #0
    bne   1f
    vldr  s1, half
    vmul.f32 s0, s0, s1
1:  ldr   pc, =0x{SET_STEP:08X}
half: .float 0.5
    .pool
"""
SRC_MOVE = f"""
    ldr   ip, =0x{FLAG:08X}
    ldrb  ip, [ip]
    cmp   ip, #0
    bne   1f
    vldr  s1, half2
    vmul.f32 s0, s0, s1
1:  push  {{r4, r5, r6, r7, r8, r9, r10, r11, lr}}
    b     0x{MOVE_ACTOR + 4:08X}
half2: .float 0.5
    .pool
"""


def assemble(addr: int, src: str):
    with tempfile.TemporaryDirectory() as d:
        s, o, elf, b = (os.path.join(d, n) for n in ("p.s", "p.o", "p.elf", "p.bin"))
        open(s, "w").write(".syntax unified\n.arm\n.global _start\n_start:\n" + src + "\n")
        for cmd in ([BIN + "as", "-mcpu=mpcore", "-mfpu=vfpv2", "-mfloat-abi=hard", "-o", o, s],
                    [BIN + "ld", "-Ttext=0x%08X" % addr, "-e", "_start", "-o", elf, o],
                    [BIN + "objcopy", "-O", "binary", "-j", ".text", elf, b]):
            r = subprocess.run(cmd, capture_output=True, text=True)
            if r.returncode:
                raise SystemExit(r.stderr.strip())
        data = open(b, "rb").read()
    return {addr + i: int.from_bytes(data[i:i + 4], "little") for i in range(0, len(data), 4)}


def bl(src: int, dst: int) -> int:
    return 0xEB000000 | (((dst - src - 8) >> 2) & 0xFFFFFF)


def b(src: int, dst: int) -> int:
    return 0xEA000000 | (((dst - src - 8) >> 2) & 0xFFFFFF)


def patches(dur=True, anim=True, move=True):
    p = {}
    if dur:
        p.update(assemble(CAVE_DUR, SRC_DUR))
        p[HOOK_DUR] = bl(HOOK_DUR, CAVE_DUR)
    if anim:
        p.update(assemble(CAVE_ANIM, SRC_ANIM))
        p[THUNK_WORD] = CAVE_ANIM
    if move:
        p.update(assemble(CAVE_MOVE, SRC_MOVE))
        p[MOVE_ACTOR] = b(MOVE_ACTOR, CAVE_MOVE)
    assert max(a for a in p if a < 0x006F3000) < 0x0057A000
    return p


CHEAT_NAME = "60 fps field TEST v1.0 (walk/run D-pad + stick, field anims), hold R for 30"


def cheat() -> str:
    """Caves and code.bin hooks always; each CRO hook only while its word holds the original (the
    field CRO is loaded and not patched yet); 60 Hz forced only while the StartMove hook is in
    place (field CRO loaded), so battles keep their own mode; R held = 30 Hz."""
    p = patches()
    lines = [f"[{CHEAT_NAME}]", "D3000000 00000000"]
    lines += [f"{a:08X} {w:08X}" for a, w in sorted(p.items()) if 0x00579000 <= a < 0x0057A000]
    lines += [f"{MOVE_ACTOR:08X} {p[MOVE_ACTOR]:08X}"]  # hook after its cave
    for a in (HOOK_DUR, THUNK_WORD):
        lines += [f"5{a:07X} {ORIG[a]:08X}", f"{a:08X} {p[a]:08X}", "D0000000 00000000"]
    lines += [f"5{HOOK_DUR:07X} {p[HOOK_DUR]:08X}", "D3000000 08000000", "20C650C1 00000000",
              "DD000000 00000100", "20C650C1 00000001", "D2000000 00000000"]
    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    import sys
    if "--cheat" in sys.argv:
        print(cheat(), end="")
    else:
        for a, w in sorted(patches().items()):
            print(f"{a:08X} {w:08X}")
