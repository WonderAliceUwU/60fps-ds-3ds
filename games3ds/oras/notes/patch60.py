"""60 fps patch for Pokemon Omega Ruby v1.0 (work in progress): the code words to write.

The cheat forces the engine's native 60 Hz mode ([sys+0xD] = 0, sys = 0x08C650B4) while the field
CRO is loaded, so update() runs every VBlank. Each hook below sends one per-update step through a
cave in the zero padding at the end of code.bin's text (0x00579604-0x0057A000, executable) that
halves it while "boosted":

  GATE      boosted = [sys+0xD] == 0 (60 Hz now) and [sys+0xF] == 0 (the game itself asked for
            30 Hz). sys+0xF is unused padding (the constructor 0x106ECC never writes it); REQ
            stores the game's own request there, so menus that are natively 60 Hz (and the bottom
            screen while one is open) are never slowed down. 0 by default = "asked for 30".
  REQ       FrameSystem_Run 0x00108A48 applies a pending request sys+0xC (0/1, 2 = none): hook its
            `mov r0,#2` at 0x00108A9C (runs only when a request is pending) -> sys+0xF = req ^ 1.
  DUR       StartMove (field CRO 0x00775084) stores a tile-step duration in updates: x2. Player and
            NPC grid walking/running (NPCs use it too). Hook `strh r2,[r4,#0x10]` at 0x007750A0.
  STEP      code.bin 0x003AE5F4, the frame advance of every proj::motion skeletal animation
            (player, NPCs, battle Pokemon/trainers): frame(+0x14) = frame + step(+0x20) per update,
            then SetFrame 0x0054EA14 / 0x0054EDCC. Hook `vldr s2,[r0,#32]` at 0x003AE618: the step
            used for the add is x0.5 (s18, the copy used only for the special-case compares, is
            untouched). Replaces the old ANIM hook (field CRO SetStepFrame thunk word 0x006F4E94),
            which halved the stored step of field anims only; both together would give x0.25.
  MOVE      code.bin MoveActor 0x004DDBF8, s0 = per-update speed of free movement (circle pad):
            x0.5. Hook: its first `push` -> `b` cave, which re-does the push.
  WAIT      field CRO 0x007CEB38 decrements a u16 wait timer (NPC wander pauses, 16..64) once per
            update: each unit takes two updates (bit 15 = half-done unit; cleared at 30 Hz).
            Hook `sub r0,r0,#1` at 0x007CEB60.
  FTIME     field CRO 0x0076C75C adds a step [r5+0x70] to each looping animation clock of a field
            object list (map/scene anims, e.g. 0x0824B6B0): x0.5. Hook `vldr s1,[r5,#0x70]` at
            0x0076C760 (s0 is free there).
  LYT       code.bin 0x0014D618, the app's nw::lyt animation updater (bottom-screen UI: AreaNav,
            sparkles...): frame += step [slot+0x1C] per update: x0.5 when boosted. Hook
            `vldr s16,[r7,#0x1C]` at 0x0014D688 (s17 is free there).
  SKY       code.bin 0x0048BCEC (xy_system::skybox, FloatCloud layers): angle += speed s16 per
            update for each cloud/sky layer (two angles, +8 and +12, both += s16): s16 x0.5. Hook
            `vldr s0,[r4,#8]` at 0x0048BD60, right after s16 is chosen (s1 is free there).
  MOTF/MOTB proj::motion character Update(float delta) = code.bin 0x003BF9C4 (skeletal motion of
            trainers/Pokemon/NPC models: frame advance uses delta). Called from DllField through
            the import thunk word 0x006F4ED4 and from DllBattle through 0x006F496C (both CROs load
            at 0x006F3000; the cheat checks the original word before writing): delta x0.5.

    patches() -> {address: u32}   (CRO addresses are runtime ones; the CRO is loaded at 0x006F3000)
    cheat() -> Gateway cheat text for Azahar (cheats.txt entry)
    .venv/bin/python games3ds/oras/notes/patch60.py [--cheat]   # prints the words or the cheat
"""
import os
import subprocess
import tempfile

BIN = "/opt/homebrew/bin/arm-none-eabi-"
SYS = 0x08C650B4
FLAG = SYS + 0xD           # 1 = 30 Hz, 0 = 60 Hz
CAVES = 0x00579610         # first cave; text padding ends at 0x0057A000
CRO_LO, CRO_HI = 0x006F3000, 0x00815000

# boosted -> Z flag set (eq). Clobbers ip only.
GATE = f"""
    ldr   ip, =0x{SYS + 0xC:08X}
    ldr   ip, [ip]
    tst   ip, #0xFF00
    tsteq ip, #0xFF000000
"""

# after GATE: ne = not boosted or an odd VBlank (skip half of the per-update work); eq = run it.
ODD = """
    bne   8f
    ldr   ip, =0x08C3BEB4
    ldr   ip, [ip]
    tst   ip, #1
    b     9f
8:  cmp   ip, ip
9:
"""

# TransVec::Start dur (r3): x2 when boosted. Bit 31 set = "already in per-update units of a
# gated caller" (set by APPEAR): cleared and not doubled.
TVEC_SRC = """
    movs  r7, r3
    bicmi r7, r7, #0x80000000
    bxmi  lr
""" + GATE + """
    lsleq r7, r7, #1
    bx    lr
"""

MOTION_SRC = """
    bne   1f
    vpush {s1}
    vldr  s1, half
    vmul.f32 s0, s0, s1
    vpop  {s1}
1:  ldr   pc, =0x003BF9C4
"""

INPUT_SRC = f"""
    ldrb  r1, [r8, r0]
    ldr   ip, =0x{FLAG:08X}
    ldrb  ip, [ip]
    cmp   ip, #0
    moveq r1, #1
    bx    lr
"""

# name: (hook address, original word, how the hook reaches the cave, cave source)
# how: "bl" = replace the instruction with a bl; "b" = replace with a b; "word" = the hook address
# holds a target address (import thunk word).
HOOKS = {
    "REQ": (0x00108A9C, 0xE3A00002, "bl", """
    ldrb  r0, [r4, #12]
    eor   r0, r0, #1
    strb  r0, [r4, #15]
    mov   r0, #2
    bx    lr
"""),
    "DUR": (0x007750A0, 0xE1C421B0, "bl", GATE + """
    lsleq r2, r2, #1
    strh  r2, [r4, #0x10]
    bx    lr
"""),
    "MOVE": (0x004DDBF8, 0xE92D4FF0, "b", GATE + """
    vldrEQ s1, half
    vmulEQ.f32 s0, s0, s1
    push  {r4, r5, r6, r7, r8, r9, r10, r11, lr}
    b     0x004DDBFC
"""),
    "WAIT": (0x007CEB60, 0xE2400001, "bl", GATE + """
    bne   1f
    tst   r0, #0x8000
    orreq r0, r0, #0x8000
    bxeq  lr
1:  bic   r0, r0, #0x8000
    sub   r0, r0, #1
    bx    lr
"""),
    "FTIME": (0x0076C760, 0xEDD50A1C, "bl", """
    vldr  s1, [r5, #0x70]
""" + GATE + """
    bxne  lr
    vldr  s0, half
    vmul.f32 s1, s1, s0
    bx    lr
"""),
    "LYT": (0x0014D688, 0xED978A07, "bl", """
    vldr  s16, [r7, #0x1C]
""" + GATE + """
    bxne  lr
    vldr  s17, half
    vmul.f32 s16, s16, s17
    bx    lr
"""),
    "SKY": (0x0048BD60, 0xED940A02, "bl", """
    vldr  s0, [r4, #8]
""" + GATE + """
    bxne  lr
    vldr  s1, half
    vmul.f32 s16, s16, s1
    bx    lr
"""),
    "MOTF": (0x006F4ED4, 0x003BF9C4, "word", GATE + MOTION_SRC),
    "MOTB": (0x006F496C, 0x003BF9C4, "word", GATE + MOTION_SRC),
    "MOTC": (0x00477580, 0xEBFD210F, "bl", GATE + MOTION_SRC),
    "SEQ": (0x006F427C, 0x003C4F98, "word", GATE + """
    bne   1f
    ldr   ip, =0x08C3BEB4
    ldr   ip, [ip]
    tst   ip, #1
    movne r1, #0
1:  ldr   pc, =0x003C4F98
"""),
    # code.bin task manager 0x3A76C4 (list of {work, fn} nodes, `blx r2` = one call per task per
    # update), run only by BattleViewSystem (0x73C350, [view+0x194]+4; not used in the field).
    # Battle view tasks are per-update: delay counters (0x76FA38: -1 per call, e.g. the 30-update
    # wait in the Poke Ball send-out), ball throw / send-out steps. Odd VBlanks skip each task when
    # boosted. Hook on the `blx r2` at 0x3A76F4 (lr = 0x3A76F8 for the tail call).
    "TASK": (0x003A76F4, 0xE12FFF32, "bl", GATE + ODD + """
    bxeq  r2
    bx    lr
"""),
    # The Pokemon appearance task 0x7775A0 (DllBattle, gated by TASK) starts a TransVec at
    # work+0x10 with dur 5 (`mov r3,#5` at 0x777A50, then TransVec::Start 0x7C9C58) and updates it
    # itself, so TVEC's doubling would make it 2x slow: mark the dur (bit 31) so TVEC keeps it.
    "APPEAR": (0x00777A50, 0xE3A03005, "bl", """
    mov   r3, #5
    orr   r3, r3, #0x80000000
    bx    lr
"""),
    # DllBattle battle camera (update ends 0x72A9F4): camera animation frame +0x1B0 += step
    # +0x1B8 per update (end +0x1B4, loop flag +0x1BC); the anim drives the camera position
    # (SetPosition 0x393250 from 0x72A8A4). Its curves contain hard cuts (keys on consecutive
    # frames), so a x0.5 step showed a half-way shot for 1 VBlank at each cut: instead the step
    # runs on even VBlanks only when boosted (the original's frames). Hook `vadd.f32 s0,s0,s2`.
    "CAM": (0x0072A9C0, 0xEE300A01, "bl", GATE + ODD + """
    beq   1f
    vsub.f32 s2, s2, s2
1:  vadd.f32 s0, s0, s2
    bx    lr
"""),
    "H3D": (0x00382128, 0xEDD01A0C, "bl", """
    vldr  s3, [r0, #48]
""" + GATE + """
    bxne  lr
    vpush {s4}
    vldr  s4, half
    vmul.f32 s3, s3, s4
    vpop  {s4}
    bx    lr
"""),
    "MSGW": (0x0071DEE4, 0xE2500001, "bl", GATE + ODD + """
    movsne r0, r0
    bxne  lr
    subs  r0, r0, #1
    bx    lr
"""),
    "IDLE": (0x00731050, 0xE2800001, "bl", GATE + ODD + """
    addeq r0, r0, #1
    bx    lr
"""),
    "TEXT": (0x003A5EE8, 0xE2800001, "bl", GATE + ODD + """
    addeq r0, r0, #1
    bx    lr
"""),
    "BWAIT": (0x00726180, 0xE2500001, "bl", GATE + ODD + """
    movsne r0, r0
    bxne  lr
    subs  r0, r0, #1
    bx    lr
"""),
    # BtlvParticle init: life countdown (+0xBC, -1 per update) doubled when boosted.
    "PLIFE": (0x0077A52C, 0x158680BC, "bl", """
    bxeq  lr
    push  {r8}
""" + GATE + """
    lsleq r8, r8, #1
    str   r8, [r6, #0xBC]
    pop   {r8}
    bx    lr
"""),
    "TVEC1": (0x007C9C68, 0xE1A07003, "bl", TVEC_SRC),
    "TVEC2": (0x007C9F48, 0xE1A07003, "bl", TVEC_SRC),
    "TVEC3": (0x007CA2E4, 0xE1A07003, "bl", TVEC_SRC),
    "LSRV": (0x00709DD8, 0xE12FFF32, "bl", GATE + ODD + """
    bxeq  r2
    mov   r0, #0
    bx    lr
"""),
    "LSRV2": (0x00709E08, 0xEB0177E8, "bl", GATE + ODD + """
    bne   1f
    b     0x00767DB0
1:  bx    lr
"""),
    "LCLI": (0x00709E44, 0xE12FFF31, "bl", GATE + ODD + """
    bxeq  r1
    mov   r0, #0
    bx    lr
"""),
    # BtlvGaugeSelf HP/EXP drain (+0x48 steps left, then +0x4C hold): odd VBlanks leave the
    # function (0x71F4A4 pushed {r4,r5,r6,lr}) before that part.
    "GAUGE": (0x0071F534, 0xE5D40050, "bl", """
    ldrb  r0, [r4, #80]
""" + GATE + ODD + """
    bxeq  lr
    pop   {r4, r5, r6, pc}
"""),
    # BattleViewSystem +0x758: negative delay before a move sequence starts (+1 per update
    # while < 0, `addlt` at 0x73594C). The next two instructions test `lt` again: force it back.
    "VDLY": (0x0073594C, 0xB2800001, "bl", """
    bxge  lr
""" + GATE + ODD + """
    addeq r0, r0, #1
    msr   CPSR_f, #0x80000000
    bx    lr
"""),
    # print::MsgWin update (0x3A6AF4, pushed {r4-r8,lr}) state 4 = print the next chars
    # (tail call to 0x3A5F18, several chars per update at fast text speed): odd VBlanks return
    # 1 ("still printing") without printing. Global (field dialogue too).
    "PRINT": (0x003A6C70, 0xE1A00004, "bl", GATE + ODD + """
    moveq r0, r4
    bxeq  lr
    mov   r0, #1
    pop   {r4, r5, r6, r7, r8, pc}
"""),
    # DllField player model (r4 = 0x08299554 in town.st, vtable field::mmodel::Move3DVisibleModel
    # area): eye-blink countdown +0x274 (u32, -1 per update, random reload). Odd VBlanks skip it.
    "BLINK": (0x0072B8C0, 0xE2422001, "bl", GATE + ODD + """
    subeq r2, r2, #1
    bx    lr
"""),
    # DllField turn-in-place start (0x775490..): byte duration [r4+0x1D] (NPCs: 8 updates);
    # the update 0x774244 lerps the facing angle by counter +0x1C / dur. Dur x2 when boosted.
    "TURN": (0x00775570, 0xE5C4601D, "bl", GATE + """
    mov   ip, r6
    lsleq ip, ip, #1
    cmp   ip, #255
    movhi ip, #255
    strb  ip, [r4, #0x1D]
    bx    lr
"""),
    # DllField jump start 0x774B3C (ledge hop etc.; work = move object + 0x10: +0 kind, +1 height
    # table, +2 signed byte counter, +3 signed byte dur, 16 for a ledge). The update 0x776030 moves
    # by counter/dur and takes the height from table [0x7E8670 + type*64] at 15*counter/dur, so
    # doubling dur keeps the shape. Dur x2 when boosted (clamped to 127).
    "JUMP": (0x00774BCC, 0xE5C59003, "bl", GATE + """
    mov   ip, r9
    lsleq ip, ip, #1
    cmp   ip, #127
    movgt ip, #127
    strb  ip, [r5, #3]
    bx    lr
"""),
    # code.bin text window update 0x419998 (BuzzNav news / PlayNav talk windows, driven from
    # DllField 0x79BB08): wait timer +0xE0 (pause between lines), -1 at 0x4199E4 and again at
    # 0x419AC4 (`subgt`, after `cmp r0,#0`) per update. Odd VBlanks skip both when boosted; the
    # second one forces `gt` back on for the `strgt` that follows.
    "NEWS1": (0x004199E4, 0xE2400001, "bl", GATE + ODD + """
    subeq r0, r0, #1
    bx    lr
"""),
    "NEWS2": (0x00419AC4, 0xC2400001, "bl", """
    bxle  lr
""" + GATE + ODD + """
    subeq r0, r0, #1
    msr   CPSR_f, #0
    bx    lr
"""),
    # DllField 0x7CE720..0x7CE79C: free-movement (circle pad) walk anim step = |actor velocity|
    # * consts, clamped (min [pc] s16, max s1), stored at +0x1DC and passed to SetStepFrame. MOVE
    # already halves the velocity and STEP halves the frame advance again, so with the pad
    # tilted a little (below the clamp) the walk anim ran at 1/4 speed per update (1/2 the
    # original per VBlank). Step x2 when boosted, before the clamp. Hook `vmul.f32 s0,s0,s2`.
    "WSTEP": (0x007CE76C, 0xEE200A01, "bl", """
    vmul.f32 s0, s0, s2
""" + GATE + """
    vaddeq.f32 s0, s0, s0
    bx    lr
"""),
    # gfl::ui::Device update (0x3702B0): the latched trigger/repeat buffers are refreshed only
    # when VBlank counter [+0x18] % divisor == 0, divisor = byte table 0x6173F8 [frame rate +0x14]
    # (1 at 60 fps, 2 at 30 fps): at 30 Hz a press stays latched for 2 VBlanks, so with updates
    # forced to every VBlank menus see each press/repeat twice (pause menu cursor jumped 2). While
    # the engine actually runs at 60 Hz ([sys+0xD] == 0) the divisor is 1.
    "INPUT1": (0x0037032C, 0xE7D81000, "bl", INPUT_SRC),
    "INPUT2": (0x0037053C, 0xE7D81000, "bl", INPUT_SRC),
    # STEP: field::mmodel::Move3DModel (vtable 0x7FAC18, DllField) with < 64 anim curves (u16
    # [r0+0x24]; characters have 0x6C..0x125) are effect/prop models such as the Littleroot
    # sparkles, whose curves have a key on every frame with abrupt changes: evaluated at x.5 they
    # show a half-way pose (flicker every 6th VBlank). For those the full step runs on even
    # VBlanks only (integer frames, the original's 30 fps cadence); everything else gets x0.5.
    "STEP": (0x003AE618, 0xED901A08, "bl", """
    vldr  s2, [r0, #32]
""" + GATE + """
    bxne  lr
    push  {r1}
    ldr   ip, [r0]
    ldr   r1, =0x007FAC18
    cmp   ip, r1
    pop   {r1}
    bne   2f
    ldrh  ip, [r0, #0x24]
    cmp   ip, #0x40
    bhs   2f
    ldr   ip, =0x08C3BEB4
    ldr   ip, [ip]
    tst   ip, #1
    bxeq  lr
    vsub.f32 s2, s2, s2
    bx    lr
2:  vpush {s3}
    vldr  s3, half
    vmul.f32 s2, s2, s3
    vpop  {s3}
    bx    lr
"""),
}


def assemble(addr: int, src: str):
    with tempfile.TemporaryDirectory() as d:
        s, o, elf, b = (os.path.join(d, n) for n in ("p.s", "p.o", "p.elf", "p.bin"))
        open(s, "w").write(".syntax unified\n.arm\n.global _start\n_start:\n" + src +
                           "\n    .balign 4\nhalf: .float 0.5\n    .pool\n")
        for cmd in ([BIN + "as", "-mcpu=mpcore", "-mfpu=vfpv2", "-mfloat-abi=hard", "-o", o, s],
                    [BIN + "ld", "-Ttext=0x%08X" % addr, "-e", "_start", "-o", elf, o],
                    [BIN + "objcopy", "-O", "binary", "-j", ".text", elf, b]):
            r = subprocess.run(cmd, capture_output=True, text=True)
            if r.returncode:
                raise SystemExit(r.stderr.strip())
        data = open(b, "rb").read()
    return {addr + i: int.from_bytes(data[i:i + 4], "little") for i in range(0, len(data), 4)}


def branch(op: int, src: int, dst: int) -> int:
    return op | (((dst - src - 8) >> 2) & 0xFFFFFF)


def layout(names=None):
    """-> (cave words, {name: (hook addr, orig, new word)})"""
    caves, hooks, at = {}, {}, CAVES
    for name, (addr, orig, how, src) in HOOKS.items():
        if names is not None and name not in names:
            continue
        words = assemble(at, src)
        caves.update(words)
        new = {"bl": branch(0xEB000000, addr, at), "b": branch(0xEA000000, addr, at), "word": at}[how]
        hooks[name] = (addr, orig, new)
        at = (max(words) + 4 + 15) & ~15
    assert at <= 0x0057A000, "caves overflow the text padding"
    return caves, hooks


def patches(names=None):
    caves, hooks = layout(names)
    p = dict(caves)
    p.update({a: new for a, _, new in hooks.values()})
    return p


def apply(emu, names=None):
    """Write the patch into a bench emulator right after load_state (before the JIT compiles the
    hooked blocks): caves and code.bin hooks always, CRO hooks only where the original word is
    there (like the cheat), through the CRO's heap alias. Returns the names of the hooks written."""
    from nopbisect import cro_alias
    caves, hooks = layout(names)
    for a, w in caves.items():
        emu.write(a, w, 4)
    done, alias = [], None
    for name, (addr, orig, new) in hooks.items():
        if CRO_LO <= addr < CRO_HI:
            if not emu.host(addr) or emu.read(addr) != orig:
                continue
            alias = cro_alias(emu, addr) if alias is None else alias
            emu.write(addr + alias, new, 4)
        else:
            emu.write(addr, new, 4)
        done.append(name)
    return done


CHEAT_NAME = "60 fps field TEST v1.0 (walk, NPCs, anims, sky, UI, text), hold R for 30"


def cheat() -> str:
    """Caves first, then code.bin hooks (always); each CRO hook only while its word holds the
    original (field CRO loaded and not patched yet); 60 Hz forced only while the DUR hook is in
    place (field CRO loaded), so battles keep their own mode; R held = 30 Hz."""
    caves, hooks = layout()
    lines = [f"[{CHEAT_NAME}]", "D3000000 00000000"]
    lines += [f"{a:08X} {w:08X}" for a, w in sorted(caves.items())]
    for addr, orig, new in hooks.values():
        if not CRO_LO <= addr < CRO_HI:
            lines += [f"{addr:08X} {new:08X}"]
    for addr, orig, new in hooks.values():
        if CRO_LO <= addr < CRO_HI:
            lines += [f"5{addr:07X} {orig:08X}", f"{addr:08X} {new:08X}", "D0000000 00000000"]
    dur = hooks["DUR"]
    lines += [f"5{dur[0]:07X} {dur[2]:08X}", "D3000000 08000000", "20C650C1 00000000",
              "DD000000 00000100", "20C650C1 00000001", "D2000000 00000000"]
    return "\n".join(lines) + "\n"


BATTLE_NAME = "60 fps battles TEST v1.0 (needs the field entry on), hold R for 30"


def cheat_battle() -> str:
    """Forces 60 Hz while DllBattle is loaded and patched (its MOTB thunk word points at the
    cave; the field entry writes it and every other DllBattle hook). Fixed: skeletal anims (STEP),
    sequences (SEQ, VDLY), H3D material anims, text printing and waits (PRINT, TEXT, MSGW),
    camera/position interpolators (TVEC*), idle timer, particle life (PLIFE), HP/EXP gauge
    (GAUGE), and the battle server/client logic itself runs on even VBlanks (LSRV, LSRV2, LCLI)
    while the view runs every VBlank. Bench: one turn 866 VBlanks vs 871 original."""
    _, hooks = layout()
    motb = hooks["MOTB"]
    lines = [f"[{BATTLE_NAME}]", f"5{motb[0]:07X} {motb[2]:08X}", "D3000000 08000000",
             "20C650C1 00000000", "DD000000 00000100", "20C650C1 00000001", "D2000000 00000000"]
    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    import sys
    if "--cheat" in sys.argv:
        print(cheat(), end="")
        if "--battle" in sys.argv:
            print()
            print(cheat_battle(), end="")
    else:
        for a, w in sorted(patches().items()):
            print(f"{a:08X} {w:08X}")
