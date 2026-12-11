"""IE 1-2-3 60 fps patch: hooks, caves and word patches (single source for the bench and the mod).

Design (gated limiter, like WoS):
- code.bin frame 0x14FF30 waits a second VBlank at 0x14FF74 (that is the 30 fps). The hook skips that
  wait while FLAG > 0 and decrements FLAG; FLAG is set to 2 by every update of a system that has
  been made right for 60 (the IE1 field and IE1 live match play). Anything else (menus, duels,
  special-move cutscenes, other games) keeps the original 30 fps, because FLAG runs out after 2 frames.
- ina_main1 main loop: `delta <= 1 -> pretend 2` (0xC18BE4 bhi -> b) so delta can be 1. Systems
  that scale by delta (3D anim players) are right at either rate. While gated at 30, delta is 2.
- IE1 field: per-update "steps" 2 -> 1 (the cave also sets FLAG), walking cap halved.
- IE1 match (MATCH60, default on): NOT rescaled. The match logic keeps running once per 2 VBlanks,
  exactly as the original (AI, RNG, clock, duels, touch), and the passes in between only render, with
  the ball, players and camera shown at the midpoint of the last two logic updates (LOGIC, PASS).

Caves live in code.bin's text padding 0x258FB0-0x259000 (0x50 bytes) and, when that is full, in POOL:
0x23116C-0x235B1C (0x49B0 bytes), a block of code.bin functions that nothing references (no branch, no
pointer, no static.crs export; notes/deadcode.py) and that never ran from power-on to the menu, IE3 new
game, IE1 field, encounter, matches and special-move cutscenes (notes/execwatch.py, execboot.py).
FLAG lives in the unused tail of the last bss page (bss ends 0x42F59C).

    from patch60 import apply; apply(emu)          # bench, right after load_state
    .venv/bin/python games3ds/ie123/notes/patch60.py   # list words
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from hook import assemble, branch  # noqa: E402

PAD, PAD_END = 0x258FB0, 0x259000
POOL, POOL_END = 0x23116C, 0x235B1C   # proven dead code.bin functions (see docstring); 0x231154-0x23116B is the
                                      # literal pool of the live function before it (session 4 boot crash)
FLAG = 0x42F5A0
ACC = 0x42F5A4                 # match: VBlanks accumulated since the last match logic update
SKIP = ACC + 4                 # match: 1 when this update skipped the logic
NEXT = ACC + 8                 # match: 1 when the next pass will skip the logic (do not read input in it)
SAVE = 0x42FA10                # match: true values of the newest replay entry and camera while they show a midpoint
S_BALL, S_PL, S_CAM, S_PCAM = 0x08, 0x1C, 0x17C, 0x184   # SAVE layout: +0 ball entry (0 = nothing shown), +4 player
                               # entries, ball x/y/h/h2/spin, 22 x (x/y/h/facing), camera, camera before the logic (0x18C)
CAM = 0x08609BA8               # IE1 match camera: x, y in screen pixels (world fx32 >> 12 minus camera = screen)
MGR = 0x0862210C               # IE1 match manager (fixed heap address)
DELTA = 0x08609B80             # ina_main1 engine delta: VBlanks since the last main-loop update
MATCH60 = os.environ.get("IE_MATCH60", "1") == "1"   # IE1 matches at 60 (IE_MATCH60=0: v0, field only)
WAIT_VSYNC = 0x1BF950          # nngxWaitVSync
M1 = (0x00A89000, 0x00C4D000)  # ina_main1.cro as mapped (CRO addresses are fixed: always here)

# name: (hook address, original word, "bl"/"blgt"/..., cave source)
# GATE, FIELD and EVENT3D share one cave (and one literal) to fit in PAD: see ENTRIES for the others.
HOOKS = {
    # frame: second VSync wait only when no 60 fps system updated in the last 2 frames
    "GATE": (0x14FF74, 0xEB01BE75, "bl", f"""
        ldr ip, =0x{FLAG:X}
        ldr r1, [ip]
        subs r1, r1, #1
        strge r1, [ip]
        bxge lr
        b 0x{WAIT_VSYNC:X}
    field:                              @ cave + 0x18: FIELD
        ldr ip, =0x{FLAG:X}
        mov r0, #2
        str r0, [ip]
        mov r0, #1
        bx lr
    event3d:                            @ cave + 0x2C: EVENT3D
        ldr ip, =0x{FLAG:X}
        ldr r1, [ip]
        and r2, r1, #1
        add r2, r2, #2
        str r2, [ip]
        tst r1, #1
        cmpeq r0, #0
        bx lr
        .ltorg"""),
}
# extra entries into a cave: name: (hook address, original word, how, cave, byte offset in the cave)
ENTRIES = {
    # IE1 field update 0xAD90E4: [field+0x1888] = delta > 0 ? 2 : 0 -> 1, and mark "60 fps scene"
    "FIELD": (0xAD90FC, 0xC3A00002, "blgt", "GATE", 0x18),
    # IE1 match special-move 3D cutscenes: update method 0xB8E0A4 of iz1_CMainPlayScreenEvent3D (vtable
    # 0xC33E80, slot +0x1C). Its 3D/effect managers step by the engine delta, so they are right at 60.
    # The nop at 0xB8E170 sits between `cmp r0, #0` (replay check) and `bne` (skip the match clock
    # tick 0xB37C80, which counts once per update). The cave marks a 60 fps scene, alternating FLAG
    # between 2 and 3 (the gate takes 1 off per frame, so the value seen next update tells the parity),
    # and on every other update forces NE so the clock ticks once per 2 VBlanks like the original.
    "EVENT3D": (0xB8E170, 0xE320F000, "bl", "GATE", 0x2C),
}

# IE1 match (only with MATCH60): live-play branch of the match process 0xB7B3AC
MATCH_HOOKS = {
    # end of the live-play branch (after manager/ball/player updates): this is a 60 fps scene
    "MATCH": (0xB7BB24, 0xE320F000, "bl", f"""
        ldr ip, =0x{FLAG:X}
        mov r1, #2
        str r1, [ip]
        bx lr
        .ltorg"""),
    # match process 0xB84FCC: run the match logic 0xB7B3AC once per 2 VBlanks (acc += delta, run when
    # acc >= 2), with the engine delta seen as 2 inside it, so the logic runs exactly as the original
    # 30 Hz game; on the other updates it is skipped (returns 0) and only rendering runs.
    # The renderer draws the ball and the players from the newest entry of the replay ring that the
    # logic records every update (0xB63894: manager+0xC1C index, +0xC18 count, 90 entries; ball
    # records 0x2C bytes at +0xEF4, 22 player records 0x28 bytes (copy of player+0xC0) at +0x1E6C).
    # At 60: after a logic update the newest entry shows the midpoint between the last two updates
    # (true values saved in SAVE); on the skipped update the true values go back. So the screen moves
    # every VBlank, one VBlank behind, and the ring (replays) and the logic always see true values.
    # The camera (CAM, whole pixels, moved by the logic) gets the same treatment.
    # Input: see INPUT below.
    "LOGIC": (0xB84FF4, 0xEBFFD8EC, "bl", f"""
        b logic
        b pass                          @ PASS entry (cave + 4)
        b input                         @ INPUT entry (cave + 8)
    pass:
        push {{r0, lr}}
        bl restore
        pop {{r0, lr}}
        b 0xA8A980
    input:                              @ Z clear = skip reading input this pass
        cmp r4, #0
        bxne lr
        push {{r0}}
        ldr ip, =0x{NEXT:X}
        ldr r0, [ip]
        cmp r0, #0
        mov r0, #0
        str r0, [ip]
        pop {{r0}}
        bx lr
    logic:
        push {{r4, r5, r6, r7, r8, r9, r10, lr}}
        mov r9, r0
        mov r10, r1
        ldr r4, =0x{DELTA:X}
        ldr r5, [r4]
        ldr r6, =0x{ACC:X}
        ldr r2, [r6]
        add r2, r2, r5
        cmp r2, #2
        bge 1f
        str r2, [r6]                    @ skipped update: true values back on screen, no logic
        mov r0, #1
        str r0, [r6, #4]
        mov r0, #0
        str r0, [r6, #8]
        bl restore
        mov r0, #0
        pop {{r4, r5, r6, r7, r8, r9, r10, pc}}
    1:  mov r2, #0
        str r2, [r6]
        str r2, [r6, #4]
        bl restore
        ldr r0, =0x{CAM:X}
        ldr r1, [r0]
        ldr r2, [r0, #4]
        ldr ip, =0x{SAVE:X}
        str r1, [ip, #{S_PCAM}]
        str r2, [ip, #{S_PCAM + 4}]
        ldr r7, =0x{MGR:X}
        ldr r8, [r7, #0xC1C]
        cmp r5, #2
        movlt r2, #2
        strlt r2, [r4]                  @ the logic sees delta 2, like the original
        mov r0, r9
        mov r1, r10
        bl 0xB7B3AC
        str r5, [r4]
        mov r9, r0
        ldr r1, =0x{FLAG:X}             @ live play ran (FLAG = 2): the next pass is a skipped one
        ldr r1, [r1]
        cmp r1, #2
        moveq r1, #1
        movne r1, #0
        str r1, [r6, #8]
        cmp r5, #1                      @ 60 fps update: show the midpoint until the next one
        bne 2f
        ldr r0, [r7, #0xC1C]
        cmp r0, r8
        beq 2f
        ldr r1, [r7, #0xC18]
        cmp r1, #2
        blge mid
    2:  mov r0, r9
        pop {{r4, r5, r6, r7, r8, r9, r10, pc}}

    restore:
        ldr ip, =0x{SAVE:X}
        ldr r0, [ip]
        cmp r0, #0
        bxeq lr
        mov r1, #0
        str r1, [ip]
        ldr r2, =0x{CAM:X}
        ldr r1, [ip, #{S_CAM}]
        str r1, [r2]
        ldr r1, [ip, #{S_CAM + 4}]
        str r1, [r2, #4]
        ldr r1, [ip, #{S_BALL}]
        str r1, [r0]
        ldr r1, [ip, #{S_BALL + 4}]
        str r1, [r0, #4]
        ldr r1, [ip, #{S_BALL + 8}]
        str r1, [r0, #8]
        ldr r1, [ip, #{S_BALL + 12}]
        str r1, [r0, #0x14]
        ldr r1, [ip, #{S_BALL + 16}]
        strh r1, [r0, #0x22]
        ldr r0, [ip, #4]
        add ip, ip, #{S_PL}
        mov r2, #22
    3:  ldr r1, [ip], #4
        str r1, [r0]
        ldr r1, [ip], #4
        str r1, [r0, #4]
        ldr r1, [ip], #4
        str r1, [r0, #8]
        ldr r1, [ip], #4
        strh r1, [r0, #0x18]
        add r0, r0, #0x28
        subs r2, r2, #1
        bne 3b
        bx lr

    mid:                                @ r0 = newest ring index
        push {{r4, r5, r6, r7, r8, lr}}
        ldr r7, =0x{MGR:X}
        subs r1, r0, #1
        addlt r1, r1, #90
        ldr ip, =0x{SAVE:X}
        mov r2, #0x2C                   @ ball entries
        add r3, r7, #0xE00
        add r3, r3, #0xF4
        mla r4, r0, r2, r3
        mla r5, r1, r2, r3
        str r4, [ip]
        add ip, ip, #{S_BALL}
        mov r6, #0
        bl midw                         @ x
        mov r6, #4
        bl midw                         @ y
        mov r6, #8
        bl midw                         @ height
        mov r6, #0x14
        bl midw                         @ height (copy used by the sprites)
        mov r6, #0x22
        bl midh                         @ spin angle
        ldr ip, =0x{SAVE:X}
        mov r2, #0x370                  @ player entries (22 x 0x28 per ring entry)
        add r3, r7, #0x1E00
        add r3, r3, #0x6C
        mla r4, r0, r2, r3
        mla r5, r1, r2, r3
        str r4, [ip, #4]
        add ip, ip, #{S_PL}
        mov r8, #22
    4:  mov r6, #0
        bl midw                         @ x
        mov r6, #4
        bl midw                         @ y
        mov r6, #8
        bl midw                         @ height
        mov r6, #0x18
        bl midh                         @ facing angle
        add r4, r4, #0x28
        add r5, r5, #0x28
        subs r8, r8, #1
        bne 4b
        ldr ip, =0x{SAVE:X}             @ camera
        ldr r0, =0x{CAM:X}
        ldr r2, [r0]
        str r2, [ip, #{S_CAM}]
        ldr r3, [ip, #{S_PCAM}]
        add r3, r3, r2
        asr r3, r3, #1
        str r3, [r0]
        ldr r2, [r0, #4]
        str r2, [ip, #{S_CAM + 4}]
        ldr r3, [ip, #{S_PCAM + 4}]
        add r3, r3, r2
        asr r3, r3, #1
        str r3, [r0, #4]
        pop {{r4, r5, r6, r7, r8, pc}}

    midw:                               @ word [r4+r6] = mean of newest [r4+r6] and previous [r5+r6], true value to [ip], ip += 4
        push {{r0, r1, r2}}
        ldr r0, [r4, r6]
        str r0, [ip], #4
        ldr r1, [r5, r6]
        subs r2, r0, r1
        rsblt r2, r2, #0
        cmp r2, #0x40000                @ a jump of 64+ px (repositioning): no midpoint
        addlt r1, r1, r0
        asrlt r1, r1, #1
        strlt r1, [r4, r6]
        pop {{r0, r1, r2}}
        bx lr

    midh:                               @ same for a u16 angle (shortest way round)
        push {{r0, r1, r2}}
        ldrh r0, [r4, r6]
        str r0, [ip], #4
        ldrh r1, [r5, r6]
        sub r2, r0, r1
        lsl r2, r2, #16
        add r1, r1, r2, asr #17
        strh r1, [r4, r6]
        pop {{r0, r1, r2}}
        bx lr
        .ltorg"""),
    # 0xB79FA4 (render pass after the logic): the 2D sprite manager 0xB383B8 only steps sprite anims
    # (by the engine delta) and refreshes positions when the logic ran; on skipped updates say it ran.
    "SPRITES": (0xB7A030, 0xE1A01005, "bl", f"""
        ldr r1, =0x{SKIP:X}
        ldr r1, [r1]
        orr r1, r1, r5
        bx lr
        .ltorg"""),
}
MATCH_ENTRIES = {
    # ina_main1 main loop, each pass, right before the delta is read (`bl nngxGetVSyncCount` thunk,
    # after the previous pass was drawn): put the true values back, so a midpoint is never left on
    # screen when the match process stops being updated (duel prompt) and input sees true values.
    "PASS": (0xC18B80, 0xEBF9C77E, "bl", "LOGIC", 4),
    # same loop, before reading keys/touch and dispatching them to the input handlers (`cmp r4, #0;
    # bne` skips that block, the game's own path): skip it on passes whose match logic will be
    # skipped, so handlers and the logic get input once per 2 VBlanks, exactly like the original.
    "INPUT": (0xC17E68, 0xE3540000, "bl", "LOGIC", 8),
}
MATCH_WORDS = {}
if MATCH60:
    HOOKS.update(MATCH_HOOKS)
    ENTRIES.update(MATCH_ENTRIES)

# plain word patches: address: (original, new)
WORDS = {
    0xC18BE4: (0x8A00003D, 0xEA00003D),  # ina_main1 main loop: allow delta = 1
    0xAD87FC: (0xE1560000, 0xE15600C0),  # field walk: cmp r6, r0       -> cmp r6, r0, asr #1
    0xAD8800: (0xC1A06000, 0xC1A060C0),  # field walk: movgt r6, r0     -> movgt r6, r0, asr #1
}

OPS = {"bl": 0xEB000000, "blgt": 0xCB000000, "b": 0xEA000000}


def layout():
    """-> (cave words {addr: word}, hooks {name: (addr, orig, new)})"""
    caves, hooks, free, start = {}, {}, [[PAD, PAD_END], [POOL, POOL_END]], {}
    for name, (addr, orig, how, src) in HOOKS.items():
        for area in free:
            words = assemble(area[0], src)
            if max(words) + 4 <= area[1]:
                break
        else:
            raise SystemExit(f"no room for cave {name}")
        caves.update(words)
        hooks[name] = (addr, orig, branch(OPS[how], addr, area[0]))
        start[name] = area[0]
        area[0] = max(words) + 4
    for name, (addr, orig, how, cave, off) in ENTRIES.items():
        hooks[name] = (addr, orig, branch(OPS[how], addr, start[cave] + off))
    return caves, hooks


def patches():
    """-> {addr: (orig, new)} for every word (caves have orig 0)."""
    caves, hooks = layout()
    from cdis import word
    p = {a: (word(a) if POOL <= a < POOL_END else 0, w) for a, w in caves.items()}
    p.update({a: (o, n) for a, o, n in hooks.values()})
    p.update(WORDS)
    if MATCH60:
        p.update(MATCH_WORDS)
    return p


def apply(emu, check=True):
    """Write the patch into a bench emulator right after load_state (before the JIT compiles it)."""
    p = patches()
    if check:
        bad = [f"{a:08X}" for a, (o, _) in p.items() if emu.read(a) != o]
        assert not bad, "unexpected original words at " + " ".join(bad)
    for a, (_, n) in p.items():
        emu.write(a, n, 4)
    emu.write(FLAG, 0, 4)


if __name__ == "__main__":
    for a, (o, n) in sorted(patches().items()):
        print(f"{a:08X} {o:08X} -> {n:08X}")
