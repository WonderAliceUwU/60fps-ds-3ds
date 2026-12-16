"""IE 1-2-3 60 fps patch: hooks, caves and word patches (single source for the bench and the mod).

Design (gated limiter, like WoS):
- code.bin frame 0x14FF30 waits a second VBlank at 0x14FF74 (that is the 30 fps). The hook skips that
  wait while FLAG > 0 and decrements FLAG; FLAG is set to 2 by every update of a system that has
  been made right for 60 (the IE1 field and IE1 live match play). Anything else (menus, duels,
  special-move cutscenes, other games) keeps the original 30 fps, because FLAG runs out after 2 frames.
- ina_main1 main loop: `delta <= 1 -> pretend 2` (0xC18BE4 bhi -> b) so delta can be 1. Systems
  that scale by delta (3D anim players) are right at either rate. While gated at 30, delta is 2.
- IE1 field: per-update "steps" 2 -> 1 (the cave also sets FLAG), walking cap halved.
- IE1 special-move 3D cutscenes (Event3D screen, REWRITES["EVENT3D"]): real 60 Hz logic. Its systems
  step by the delta; the gate opens only while the special move's anim is bound and playing, and the
  match clock ticks every other update (FLAG alternates 2/3 for the parity).
- IE1 match (MATCH60, default on): NOT rescaled. The match logic keeps running once per 2 VBlanks,
  exactly as the original (AI, RNG, clock, duels, touch), and the passes in between only render, with
  the ball, players and camera shown at the midpoint of the last two logic updates (LOGIC, PASS).

Caves live in code.bin's text padding 0x258FB0-0x259000 (0x50 bytes, full: GATE/FIELD/EVENT3D) and, for
hooks in ina_main1, in blocks freed inside ina_main1 by packing a function in place (notes/compact.py drops
the port's leftover nops; ~1000 blocks, the biggest 0xB8 bytes, so keep caves small). POOL (dead code.bin
functions, 0x23116C-0x235B1C) is NOT used: caves there black-screened the Retroid at cold boot (session 5).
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
MATCH60 = os.environ.get("IE_MATCH60", "0") == "1"   # dropped midpoint mode (session 4), kept for reference
LIVE60 = os.environ.get("IE_LIVE60", "1") == "1"     # IE1 live match play with real 60 Hz logic (session 6)
WAIT_VSYNC = 0x1BF950          # nngxWaitVSync
M1 = (0x00A89000, 0x00C4D000)  # ina_main1.cro as mapped (CRO addresses are fixed: always here)

# name: (hook address, original word, "bl"/"blgt"/..., cave source)
# GATE, FIELD and EVENT3D share one cave (and one literal) to fit in PAD: see ENTRIES and REWRITES.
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
    event3d:                            @ cave + 0x2C: EVENT3D (r1 = speed of anim entry 0, 0 until its anim is loaded)
        cmp r1, #0
        bxeq lr                         @ not playing yet: stay at 30, Z set = tick the clock
        ldr ip, =0x{FLAG:X}
        ldr r1, [ip]
        ands r0, r1, #1                 @ Z clear: skip the clock tick on this update
        add r2, r0, #2
        str r2, [ip]
        bx lr
        .ltorg"""),
}
# extra entries into a cave: name: (hook address, original word, how, cave, byte offset in the cave)
ENTRIES = {
    # IE1 field update 0xAD90E4: [field+0x1888] = delta > 0 ? 2 : 0 -> 1, and mark "60 fps scene"
    "FIELD": (0xAD90FC, 0xC3A00002, "blgt", "GATE", 0x18),
}

# In-place rewrites of CRO code: name: (start address, original words, source assembled at start).
# The source may use {CAVE_<name>} for a cave entry (GATE start + offset).
REWRITES = {
    # IE1 match special-move 3D cutscenes: update method 0xB8E0A4 of iz1_CMainPlayScreenEvent3D (vtable
    # 0xC33E80, slot +0x1C). Its anim/camera/effect managers step by the engine delta, so the cutscene
    # plays at the original speed with delta 1. Its tail (0xB8E160-0xB8E1A8, with 2 nops) is rewritten
    # in place: after the replay check, the cave EVENT3D (GATE + 0x2C) gets the speed of anim entry 0
    # ([[[0x86098C0]+0xC]+0x10]+0x948, 0 until its anim resource is loaded and bound). Only then: FLAG alternates 2/3 (the gate takes 1
    # off per frame, so the value seen next update gives the parity) and the match clock tick 0xB37C80
    # (once per update) runs on every other update, so it ticks once per 2 VBlanks like the original.
    # Loading (anim entry states 1/2, then the anim resource itself, ~25 + ~12 updates) stays at 30: the
    # loader advances once per main-loop pass, so at 60 it would finish in half the VBlanks. The tail call to 0xB37C80 becomes bl + the
    # unchanged epilogue at 0xB8E1AC (same return value).
    "EVENT3D": (0xB8E158, [0xE320F000, 0xEBFE934B, 0xE59F0068, 0xE320F000, 0xEBFF773A, 0xE3500000,
                           0xE320F000, 0x1A00000C, 0xE59F0038, 0xEBFD9801, 0xE2401A01, 0xE2511011,
                           0x1A000003, 0xE8BD4070, 0xE3A01001, 0xE59F0034, 0xEAFEA6B8, 0xE8BD4070,
                           0xE3A01000, 0xE59F0024, 0xEAFEA6B4], """
        bl 0xB32E90                     @ moved up over the nop at 0xB8E158 (r0 = [0x086099A0] already)
        ldr r0, [pc, #0x6C]             @ =0x0862210C (match manager, literal at 0xB8E1D0)
        bl 0xB6BE58                     @ replay running?
        cmp r0, #0
        bne 0xB8E1AC
        ldr r1, [r5]                    @ r5 = 0x086098C0: event anim manager
        ldr r1, [r1, #0xC]              @ anim entries (0x1C bytes each, +0xD state, +0x10 anim object)
        cmp r1, #0
        ldrne r1, [r1, #0x10]
        cmpne r1, #0
        ldrne r1, [r1, #0x948]          @ anim player (object + 0x910) speed: 0 until the anim is bound
        bl {CAVE_EVENT3D}
        bne 0xB8E1AC                    @ skip the clock tick on this update
        ldr r0, [pc, #0x24]             @ =0x08615F64 (literal at 0xB8E1B8)
        bl 0xAF4188
        sub r1, r0, #0x1000
        subs r1, r1, #0x11
        moveq r1, #1
        movne r1, #0
        ldr r0, [pc, #0x24]             @ =0x0862210C (literal at 0xB8E1D0)
        bl 0xB37C80                     @ match clock tick, then the original epilogue at 0xB8E1AC"""),
}
CAVE_OFFSETS = {"EVENT3D": ("GATE", 0x2C)}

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
# IE1 live match play at real 60 Hz (LIVE60): the match logic 0xB7B3AC runs every VBlank with delta 1,
# and its per-update speeds, timers and rates are rescaled (LIVE_WORDS, LIVE_REWRITES).
LPAR = FLAG + 4                # live play: parity of the 60 Hz updates (flips on each one)
DEC = FLAG + 8                 # 1 on updates that do a 30 Hz tick (always at 30), 0/1 in turn at 60: per-update
                               # timers subtract DEC instead of 1, so they last the same real time
LIVE_HOOKS = {
    # end of the live-play branch of 0xB7B3AC (a nop): this scene runs at 60 (FLAG = 2) and LPAR flips.
    # Only r0 and ip are used (the branch goes on with `b 0xB7BB40`, which reloads r0).
    "LIVE": (0xB7BB24, 0xE320F000, "bl", f"""
        ldr ip, =0x{FLAG:X}
        ldr r0, [ip, #4]
        eor r0, r0, #1
        str r0, [ip, #4]
        mov r0, #2
        str r0, [ip]
        bx lr
    tick:                               @ cave + 0x1C: TICK (r0 = mgr, r1 = 0)
        ldr ip, =0x{DEC:X}
        ldr ip, [ip]
        cmp ip, #0
        bxeq lr                         @ 60 Hz live play: the clock ticks on every other update only
        b 0xB37C80
        .ltorg"""),
}
SCALE = FLAG + 0x10           # original LOGIC_MOVE_STEP (mgr+0x155E4) and ball dt (mgr+0x155E8), 0 until seen
LIVE_HOOKS.update({
    # 0xB7B3AC, first call of every match update (`bl 0xB824B8`, always runs): DEC for this update, and the
    # match's step sizes for it. FLAG 0 (30 Hz update): DEC = 1, steps = originals (first seen value kept in
    # SCALE). FLAG > 0 (1 VBlank after a 60 Hz live update): DEC = LPAR, steps halved. LOGIC_MOVE_STEP scales
    # every player's max speed (0xB6A370, 0xAA2370); the ball dt is added to the ball's time [+0x44] by the
    # ball controller ([mgr+0xB3C], dt copy at +8), and the ball's position and height are closed-form in t.
    "DEC": (0xB7B3C4, 0xEB001C3B, "bl", f"""
        push {{r0, r1, r2, r3}}
        ldr ip, =0x{FLAG:X}
        ldr r0, [ip]
        cmp r0, #0
        ldrne r1, [ip, #4]
        moveq r1, #1
        str r1, [ip, #8]                @ DEC
        ldr r3, =0x{MGR + 0x155E4:X}
        add ip, ip, #0x10               @ SCALE
        ldr r1, [ip]
        cmp r1, #0
        ldreq r1, [r3]
        streq r1, [ip]                  @ first time: keep the original move step
        cmp r0, #0
        asrne r1, r1, #1
        str r1, [r3]
        ldr r1, [ip, #4]
        cmp r1, #0
        ldreq r1, [r3, #4]
        streq r1, [ip, #4]              @ and the ball dt
        cmp r0, #0
        asrne r1, r1, #1
        str r1, [r3, #4]
        ldr r3, =0x{MGR:X}
        ldr r3, [r3, #0xB3C]
        cmp r3, #0
        strne r1, [r3, #8]              @ ball controller's copy of dt
        pop {{r0, r1, r2, r3}}
        b 0xB824B8
        .ltorg"""),
    # 0xB84FCC (match process): tail call of 0xA9B890 after each logic update = per-player countdowns
    # (+0xFE, +0xD2/+0xD4, +0x104, +0x106, +0x118, +0x102, +0x10A): only on DEC updates
    "TAIL": (0xB8505C, 0xEAFC5A0B, "b", """
        ldr ip, =0x{0:X}
        ldr ip, [ip]
        cmp ip, #0
        bne 0xA9B890
        bx lr
        .ltorg""".format(DEC)),
})
DUEL60 = os.environ.get("IE_DUEL60", "1") == "1"     # IE1 duels (match state 11) with real 60 Hz logic
if DUEL60:
    LIVE_HOOKS.update({
        # 0xB7B3AC, state 11 (duel: intro sub 10/11, command prompt sub 12, ...): `ldrb r0, [r4, #0xd]` at the
        # head of its sub-state switch. This update is a 60 Hz one: FLAG = 2, LPAR flips (DEC alternates).
        "DUEL": (0xB7B4D4, 0xE5D4000D, "bl", f"""
            ldr ip, =0x{FLAG:X}
            ldr r0, [ip, #4]
            eor r0, r0, #1
            str r0, [ip, #4]
            mov r0, #2
            str r0, [ip]
            ldrb r0, [r4, #0xD]
            bx lr
            .ltorg"""),
    })
# per-update timers: name: (address, original word, condition of the original, instruction using ip = DEC).
# The word becomes `bl<cond>` to a cave `ldr ip, =DEC; ldr ip, [ip]; <instruction>; bx lr` (flags kept).
DEC_SITES = {
    # 0xA93A28 (per player, from the manager update): player+0x100 timer, `subgt r1, r2, #1`
    "T_P100": (0xA93CBC, 0xC2421001, "gt", "sub r1, r2, ip"),
    # 0xA94E18 (steering): player+0x108 "give up" countdown (compared with distance / max speed)
    "T_P108": (0xA952A4, 0xE2400001, "", "sub r0, r0, ip"),
    # 0xA94E18: stamina recovery counter [player+0x94+0x18] counts up to [+0x1A]
    "T_STAM": (0xA957F4, 0xE2800001, "", "add r0, r0, ip"),
    # 0xAA2370 (state 9 speed profile): phase player+0x115 (0..7) steps once per update
    "T_P115": (0xAA24A8, 0xE2800001, "", "add r0, r0, ip"),
    # 0xB37768 manager update: mgr+0x15572 timeout countdown
    "T_M572": (0xB378A4, 0xE2411001, "", "sub r1, r1, ip"),
    # 0xA97xxx dribble: phase counter (0..15, acts below 7) steps once per update
    "T_DRIB": (0xA975FC, 0xE2800001, "", "add r0, r0, ip"),
    # 0xB83048 (states sharing the live branch, so at 60 too): end countdown [proc+0x10] of state 0x23 and of
    # 0x29/0x2B (goal celebration). Found in IE2 first (player report: celebration too fast), same code here.
    "T_PR10A": (0xB83080, 0xE2400001, "", "sub r0, r0, ip"),
    "T_PR10B": (0xB83234, 0xE2400001, "", "sub r0, r0, ip"),
}
# per-update decisions with a random roll: name: (call site, original `bl` word, function). On updates
# without DEC the call is skipped and returns 0 (= "no action now", the path the original takes when
# the roll fails), so the decision is tried at the original rate per real second.
DEC_CALLS = {
    # 0xA9A028 (player state handler, flag +0x17C & 0x40): 0xAABFE4 rolls rand(100) (and rand(30) in
    # 0xAA9A20) to act now; measured 222 rolls vs 35 in the original over 1200 VBlanks without this
    # (session 6b: "R_AABFE4": (0xA9A09C, 0xEB0047D0, 0xAABFE4), gating the AI decision 0xAABFE4 itself. Replaced
    # by THINK: 0xAABFE4 is not only a roll, skipping it made the player re-think on the next update.)
    # 0xB84FCC (match process, every state): 0xB4DD38(0x8614AF0, 0) = 2D banner/text layer manager (48 entries
    # of 0x48 at +0x24: start delay +8, move timer +0x34 with velocity +0x38/+0x3C, lifetime +0xA, anim
    # frame +7, all per update, e.g. the duel's "Roba el balon" banner holds the duel intro, sub 11, for 12
    # VBlanks). Run it on DEC updates only: banners keep the original 30 Hz steps and timing.
    "R_B4DD38": (0xB8500C, 0xEBFF2349, 0xB4DD38),
}
for _n, (_a, _o, _f) in DEC_CALLS.items():
    LIVE_HOOKS[_n] = (_a, _o, "bl", f"""
        ldr ip, =0x{DEC:X}
        ldr ip, [ip]
        cmp ip, #0
        moveq r0, #0
        bxeq lr
        b 0x{_f:X}
        .ltorg""")
for _n, (_a, _o, _c, _i) in DEC_SITES.items():
    LIVE_HOOKS[_n] = (_a, _o, "bl" + _c, f"""
        ldr ip, =0x{DEC:X}
        ldr ip, [ip]
        {_i}
        bx lr
        .ltorg""")
LIVE_HOOKS.update({
    # 0xB37768 manager update, AI think section 0xB37AF0-0xB37B94: the priority player [mgr+0xB4D] or, round robin
    # from [mgr+0xB4C], the first player whose +0x117 "re-think" flag is set runs 0xA93058 -> 0xA93178 (next
    # action, 0xA9A028 -> 0xAABFE4 decisions with rand(100)/rand(30)). One decision per update, so at 60 Hz the
    # teams decided twice as often (0xAABFE4 rolls 87 vs 32 in zeus_ko over 1200 VBlanks). Run the section on
    # DEC updates only: decisions at the original rate and quantization; [mgr+0xB54] then counts DEC updates,
    # so its threshold stays at the original 10 (session 6b had raised it to 20).
    "THINK": (0xB37AF0, 0xE2847C0B, "bl", f"""
        add r7, r4, #0xB00
        ldr ip, =0x{DEC:X}
        ldr ip, [ip]
        cmp ip, #0
        bxne lr
        b 0xB37B94
        .ltorg"""),
})
LIVE_ENTRIES = {
    # 0xB7B3AC, start of every match update: match clock tick 0xB37C80 (clock 0x8639EE0 += [mgr+0xB50] = 12,
    # two countdowns at mgr+0x154C0 -= 12, [mgr+0xBD8] -= 1) once per 2 updates while live play runs at 60
    "TICK": (0xB7B424, 0xEBFEF215, "bl", "LIVE", 0x1C),
}
LIVE_WORDS = {
    # (session 6b: 0xB37B6C [mgr+0xB54] threshold 10 -> 20. Not needed with THINK: it counts DEC updates now.)
}
LIVE_STEP2 = os.environ.get("IE_LIVE_STEP2", "1") == "1"   # step 2: accelerations and per-update factors
if LIVE_STEP2:
    # Static (also seen by the few match states that stay at 30: kick-off positioning, etc.)
    LIVE_WORDS.update({
        0xAA3A94: (0x266, 0x133),            # literal: accel per update = M*0.15 -> 0.075 (M halved too: /4)
        0xA957A4: (0x266, 0x133),            # literal: A94E18 accel floor, same
        0xAA98C4: (0xE3A0107B, 0xE3A0103D),  # 0xAA98A0 braking: M*0x7B -> M*0x3D per update
        0xA955B0: (0xE0808080, 0xE04881C8),  # sharp turn: speed*0.75 per update -> speed*0.875 (sqrt 0.866)
        0xA955BC: (0xC2800B01, 0xC2800C02),  # sharp turn: heading +0x71C per update -> +0x390
        0xA955C0: (0xC2800FC7, 0xC2800E19),
        0xA955C4: (0xD2800B3E, 0xD2800B3F),  # and -0x71C -> -0x390
        0xA955C8: (0xD28000E4, 0xD2800070),
        0xC196C8: (0xE2400B02, 0xE2400B01),  # rolling ball: speed -= 0x800 per update -> 0x400
        0xC1978C: (0xE08002C2, 0xE0800342),  # ball spin angle += speed>>5 per update -> >>6
        0xAA1E8C: (0xE351001E, 0xE351003D),  # mgr+0x15594 AI cycle of 31 updates -> 62
    })
if LIVE60:
    assert not MATCH60, "IE_MATCH60 and IE_LIVE60 both hook 0xB7BB24"
    HOOKS.update(LIVE_HOOKS)
    ENTRIES.update(LIVE_ENTRIES)
if MATCH60:
    HOOKS.update(MATCH_HOOKS)
    ENTRIES.update(MATCH_ENTRIES)

# IE1 adventure phase (field, map, pause menu and every menu screen opened from it) at 60 (session 10, MENU60):
# the main loop dispatches each phase's screen manager (vt+0x1C, r1 = 0 main / 1 sub screen); the adventure
# manager's dispatcher 0xB926BC runs [mgr+0x2C]/[mgr+0x30] (CMainAdventureScreenMap + CSubAdventureScreen in the
# field, CSubAdventureScreenCmdMenu in the pause menu, the menu screens behind it). In matches another manager
# runs instead. Measured (menucmp.py): menu animations step by the engine delta, so the gate alone is right.
# The cave opens the gate only while the main screen [mgr+0x2C] is one of ADV_VT1.
MENU60 = os.environ.get("IE_MENU60", "1") == "1"
# main screens (vtables = address of the GetName slot) during which the adventure phase runs at 60: the field
# map (field, pause menu, submenus) and the menu screens opened from it. Not listed (stay at 30 as before):
# story 3D scenes (CMainAdventureScreenEvent3D), mini-games, wireless/tournament screens.
ADV_VT1 = [
    0xC34044,                                   # CMainAdventureScreenMap
    0xC32E04, 0xC32F10, 0xC33398, 0xC3384C,     # MenuScreen Item, Shop, Equip, Binder
    0xC338C4, 0xC3393C, 0xC33D70, 0xC340BC,     # Emblem, Tokkun, Uniform, Waza_den
    0xC344A4, 0xC34530, 0xC345A8, 0xC34D9C,     # EnterName, Formation, GlobalMap, CharaSelect
    0xC34E14, 0xC34E8C, 0xC354A8, 0xC35AF8,     # EmblemCheck, ReplaceUnit, SpecialCommand, TokkunCharaSelect
    0xC35DC8,                                   # Waza_denCharaSelect
    0xC32E7C, 0xC35310, 0xC35634, 0xC356DC, 0xC35770,   # Save (and the vtables that share its GetName)
]
if MENU60:
    HOOKS["ADV"] = (0xB926BC, 0xE3510000, "b", f"""
        ldr r2, [r0, #0x2C]             @ main screen (r2, r3, ip are free here)
        cmp r2, #0
        beq done
        ldr r2, [r2]                    @ its vtable
        adr ip, table
    next:
        ldr r3, [ip], #4
        cmp r3, #0
        beq done
        cmp r3, r2
        bne next
        ldr ip, =0x{FLAG:X}
        mov r2, #2
        str r2, [ip]
    done:
        cmp r1, #0                      @ moved instruction
        b 0xB926C0
    table:
        .word {", ".join(f"0x{v:X}" for v in ADV_VT1)}, 0
        .ltorg""")

# IE1 title screen (session 11, TITLE60, `IE_TITLE60=0` = off): the title manager's dispatcher 0xAC6360 (same
# bytes as the adventure one, shared by every manager that uses the generic class) opens the gate while the main
# screen is CMainTitleScreenInit (logo intro + Nueva partida/Continuar/Conexion menu). Its logo/menu layouts step by a
# constant dt 1.0 per update in the sub screen's layout list (0xB04ED4: `vldrne s16, =1.0` at 0xB04EFC): TDT gives
# dt 0.5 when the engine delta is 1. State 5 (fade-out after a choice, per-update fader) stays at 30. The idle countdown to the attract demo ([screen+0x28] in state 4, -1 per update
# at 0xB13B2C) gets +1 back on every other 60 Hz update (HPAR parity, the hexagon menu's word: never both at once).
TITLE60 = os.environ.get("IE_TITLE60", "1") == "1"
# Screen fader real-time at 60 (session 12, `IE_FADE60=0` = off): the fader 0xB53B74 steps once per update, so every
# fade (field events, story scene changes) ran 2x where the gate is open. TFADE (below) and AFADE (the adventure
# manager's copy of the method, 0xB924A4) skip it on odd VBlank counts while the engine delta is 1.
FADE60 = os.environ.get("IE_FADE60", "1") == "1"
VT_TITLE1 = 0xC3359C            # iz1_CMainTitleScreenInit
if FADE60:
    # defined before TFADE: TFADE's non-title path branches into this cave (@@AFADE@@); its first 4 instructions stamp ADVVB and TFADE enters after them
    HOOKS["AFADE"] = (0xB924B4, 0xEBFF05AE, "bl", f"""
        ldr ip, =0x002B3AFC             @ stamp ADVVB (VM30 runs at 30 only in the adventure phase)
        ldr r1, [ip]
        ldr ip, =0x{FLAG + 0x30:X}
        str r1, [ip]
        ldr ip, =0x{DELTA:X}
        ldr r1, [ip]
        cmp r1, #1
        bne fade
        ldr ip, =0x002B3AFC             @ VBlank count
        ldr r1, [ip]
        tst r1, #1
        bxne lr
    fade:
        b 0xB53B74
        .ltorg""")

# Event script VM at 30 Hz (session 12, `IE_VM30=0` = off; IE2 twin in ie2_match.py). The VM's per-update function
# 0xB4B268 copies the engine delta to [ctx+0x174] (every wait command subtracts it) and walks the command list. Waits
# were real time, but each command that yields costs one update, so story scripts ran ahead at 60. Hook on its
# `ldr r0, =0x08609B80`: while the delta is 1, an update less than 2 VBlanks after the last one that ran the VM
# (VML; session 13, was "odd VBlanks", which stalled IE2's special moves) returns 1 ("still running", the function's exit 0xB4B368)
# without stepping, even ones run with delta 2 (VMD feeds the original `ldr r0, [r0]`).
VM30 = os.environ.get("IE_VM30", "1") == "1"
VMD = FLAG + 0x2C
ADVVB = FLAG + 0x30           # VBlank count of the last adventure-phase update (stamped by AFADE)
if VM30:
    HOOKS["VM30"] = (0xB4B27C, 0xE59F00E8, "bl", f"""
        ldr r0, =0x{DELTA:X}
        ldr r0, [r0]
        cmp r0, #1
        bne store
        ldr ip, =0x002B3AFC             @ VBlank count (r1, r2 are dead here and at the exit)
        ldr r1, [ip]
        ldr ip, ={ADVVB:#x}             @ VBlank of the last adventure-phase update (AFADE)
        ldr r2, [ip]
        sub r2, r1, r2
        cmp r2, #3
        bhi store                       @ not in the adventure phase (a match): delta 1 as before
        tst r1, #1
        movne r0, #1
        bne 0xB4B368                     @ the function's exit (cave and VM are in the same CRO)
        mov r0, #2
    store:
        ldr ip, ={VMD:#x}
        str r0, [ip]
        mov r0, ip
        bx lr
        .ltorg""")

if TITLE60:
    HOOKS["TITLE"] = (0xAC6360, 0xE3510000, "b", f"""
        cmp r1, #0
        bne done                        @ only on the main-screen call (r1 = 0), once per update
        ldr r2, [r0, #0x2C]
        cmp r2, #0
        beq done
        ldr r3, [r2]
        ldr ip, =0x{VT_TITLE1:X}
        cmp r3, ip
        bne done
        ldrb r3, [r2, #0xC]             @ title state
        cmp r3, #5                      @ fade-out to the next screen: per-update fader, stays at 30
        beq done
        ldr ip, =0x{FLAG:X}
        ldr r1, [ip]
        cmp r1, #1                      @ the last frame went through the gate at 60
        ldr r1, [ip, #0x20]
        eoreq r1, r1, #1
        movne r1, #1
        str r1, [ip, #0x20]             @ HPAR: 0 on every other update at 60 (TFADE)
    open:
        mov r3, #2
        str r3, [ip]
        mov r1, #0                      @ main-screen call
    done:
        cmp r1, #0                      @ moved instruction
        b 0xAC6364
        .ltorg""")
    # Screen fader step 0xB53B74 (one step per update), called from the base phase manager's method 0xAC6310
    # (main loop, after the dispatcher): skipped on every other update while the title has the gate open.
    # Screen fader step 0xB53B74 (one step per update), called from the base phase manager's method 0xAC6310
    # (main loop, after the dispatcher): skipped on every other update (HPAR 0) while the title has the gate open.
    # The same updates undo the idle countdown to the attract demo ([screen+0x28] in state 4, -1 per update; it
    # leaves state 4 on the update it reaches 0).
    HOOKS["TFADE"] = (0xAC6320, 0xEB023613, "bl", f"""
        ldr ip, =0x{FLAG:X}
        ldr r1, [ip]
        cmp r1, #2
        bne go
        ldr r1, [r4, #0x2C]
        cmp r1, #0
        beq go
        ldr r2, [r1]
        ldr r3, =0x{VT_TITLE1:X}
        cmp r2, r3
        bne go
        ldr r2, [ip, #0x20]
        cmp r2, #0
        bne fade                        @ title: HPAR alone decides
        ldrb r2, [r1, #0xC]
        cmp r2, #4
        cmpeq r5, #0                    @ called once per screen (r5): undo once
        ldreq r2, [r1, #0x28]
        addeq r2, r2, #1
        streq r2, [r1, #0x28]
        bx lr
    go:
        {"b @@AFADE@@+16" if FADE60 else ""}   @ past the ADVVB stamp: not an adventure update
    fade:
        b 0xB53B74
        .ltorg""")
    HOOKS["TDT"] = (0xB04EFC, 0x1D9F8AB0, "blne", f"""
        ldr ip, =0x{DELTA:X}
        ldr ip, [ip]
        cmp ip, #1
        vldreq s16, half
        vldrne s16, one
        movs ip, #1                     @ back to NE (called only on NE, the caller branches on it next)
        bx lr
    one:
        .word 0x3F800000
    half:
        .word 0x3F000000
        .ltorg""")

# IE1 play-phase dialogs (session 11, PRE60, off by default, `IE_PRE60=1` = on): the field dialog before a match or a duel runs
# with the play manager's main screen iz1_CMainPlayScreenEventDummy (vtable 0xC34AE8) and no sub screen; its text
# and field paces by the engine delta (gate forced open on enc.st: every bottom image at the original VBlank). The
# play manager's update 0xAEFC28 calls the generic dispatcher at 0xAEFC30: the gate opens there for that screen.
# What follows (CMainPlayScreen + CSubPlayScreenPlayerIntro: the "Condicion para ganar" panel, the DUELO banner,
# then CSubPlayScreenActionMini) steps per update (2x with the gate open) and stays at 30.
# OFF by default: on enc.st it gives 60 swaps but not one new image (static field, text revealed in steps), and
# it would open the gate in dialogs during a match too (match process DEC/steps follow FLAG), untested there.
PRE60 = os.environ.get("IE_PRE60", "0") == "1"
VT_EVDUMMY1 = 0xC34AE8
if PRE60:
    HOOKS["PRE"] = (0xAEFC30, 0xEBFF59CA, "bl", f"""
        cmp r1, #0
        bne 0xAC6360
        ldr r2, [r0, #0x2C]
        ldr r3, [r0, #0x30]
        cmp r2, #0
        cmpne r3, #0
        bne 0xAC6360                    @ a sub screen: not the dialog
        cmp r2, #0
        beq 0xAC6360
        ldr r2, [r2]
        ldr r3, =0x{VT_EVDUMMY1:X}
        cmp r2, r3
        bne 0xAC6360
        ldr ip, =0x{FLAG:X}
        mov r2, #2
        str r2, [ip]
        b 0xAC6360
        .ltorg""")


# plain word patches: address: (original, new)
WORDS = {
    0xC18BE4: (0x8A00003D, 0xEA00003D),  # ina_main1 main loop: allow delta = 1
    0xAD87FC: (0xE1560000, 0xE15600C0),  # field walk: cmp r6, r0       -> cmp r6, r0, asr #1
    0xAD8800: (0xC1A06000, 0xC1A060C0),  # field walk: movgt r6, r0     -> movgt r6, r0, asr #1
    # Actor move check (IE2 0xAE3350, here 0xB4D440..): a colliding (sliding) step shorter than [field+0x14] counts as
    # "stuck" and a scripted walk ends at once (event walkers stay put, then the script hides them). Steps are 1 at
    # 60, so the step length is doubled before the compares (session 12, ie2_field.py has the IE2 pair).
    0xB4D5C8: (0xE35B0000, 0xE1A00080),  # cmp fp, #0  -> lsl r0, r0, #1
    0xB4D5CC: (0xE320F000, 0xE35B0000),  # nop         -> cmp fp, #0
}
if MENU60:
    # D-pad/button auto-repeat in the main loop (0xC17EC8, one halfword per button at 0x8645578): +1 per update,
    # repeat when > 16 then back to 14 (first repeat 17 updates after the press, then every 4). Made real-time:
    # + engine delta (2 per update at 30, 1 per VBlank at 60; capped at 3 so a long load does not fire a repeat at
    # once), press sets it, repeat when > 33, then back to 26 + delta. Same VBlanks as the original at both rates
    # (measured: first repeat 34 VBlanks after the press, then every 8). The loop's 0xFFFF mask (sb) is not needed
    # (16 buttons, r0 is reloaded after the loop), which frees a word for the cap.
    WORDS.update({
        0xC17EBC: (0xE3A0B00E, 0xE5175008),  # mov fp, #0xe   -> ldr r5, [r7, #-8] (delta 0x8609B80)
        0xC17EC0: (0xE0609800, 0xE6E25015),  # rsb sb, r0, r0, lsl #16 -> usat r5, #2, r5 (cap 3)
        0xC17EC4: (0xE1A05000, 0xE285B01A),  # mov r5, r0 (1) -> add fp, r5, #26 (value after a repeat)
        0xC17F18: (0xE0090080, 0xE1A00080),  # and r0, sb, r0, lsl #1 -> lsl r0, r0, #1
        0xC17EE0: (0xE35E0010, 0xE35E0021),  # cmp lr, #0x10  -> #0x21
        0xC17EF0: (0x928EE001, 0x908EE005),  # addls lr, lr, #1 -> addls lr, lr, r5
    })

# Hexagon game selector (ina_menu.cro, session 11, HEX60, `IE_HEX60=0` turns it off). Everything that moves there
# runs from the code.bin scene update 0x1763DC (only the hexagon menu runs it): [vt+0x50] (ina_menu's per-state
# code), the script VM 0x21BB48 (the menu logic: waits [ctx+0x25C] and script variables count updates), 0x108374,
# the layout animation step 0x1633AC (frame += dt / 60 * 60 with dt = 1.0, a constant) and 0x14DD40.
# Patch: the scene update opens the gate (FLAG = 2) and the script VM runs on one update per 2 VBlanks (HPAR, like
# DEC in matches: always at 30), and the layout animations step by dt 0.5 on 60 Hz updates. While the game loads
# what was picked, it runs the frame at 60 by itself (frame mode [0x2DB420] = 0x402 skips both VSync waits, the gate
# included, so FLAG is still 2 at the next update): then everything runs as in the original (script every update,
# dt 1.0). Room: 0x1633AC walks its two layout lists with two copies of one loop, rewritten in place as one loop;
# the cave sits in the freed words.
HEX60 = os.environ.get("IE_HEX60", "1") == "1"
HPAR = FLAG + 0x20              # hexagon menu: 1 on updates that run the script VM (always at 30, every other one at 60)
HSTEP = FLAG + 0x24             # hexagon menu: FLAG - 1 as the scene update found it: 0 = this update runs at 60 through
                                # the gate (dt 0.5), -1 = at 30, 1 = the game's own 60 (loading)
HNEXT = FLAG + 0x28             # hexagon menu: 1 = the next update skips the script VM, so its input read is skipped
                                # too (consumed by the input task, so a stale 1 costs at most one read after the menu)
HEX_LO, HEX_HI = 0x1633AC, 0x163480     # layout animation step (+ literal pool), single caller 0x176610
HEX_SRC = f"""
        push {{r4, r5, r6, r7, r8, sb, sl, lr}}
        mov r8, r0                      @ layout manager [0x2A1630]
        vpush {{d8}}
        bl 0x1BA31C
        ldr r0, =0x{FLAG:X}
        ldr r0, [r0, #0x24]             @ HSTEP
        cmp r0, #0
        moveq r1, #0x3F000000           @ dt 0.5 per 60 Hz update
        movne r1, #0x3F800000           @ dt 1.0 per 30 Hz update (the original constant)
        vmov s16, r1
        mov sb, #0x154                  @ the two lists: [mgr+0x154] (top), [mgr+0x158] (bottom)
    outer:
        ldr r6, [r8, sb]
        ldrd r4, r5, [r6, #4]
    inner:
        cmp r4, r5
        beq next
        ldr r7, [r4]
        cmp r7, #0
        ldrne r0, [r7, #8]
        cmpne r0, #0
        beq skip
        ldr r0, [r6]
        ldr r1, [r0]
        mov r0, r6
        blx r1
        add r1, r7, #0x1000
        strb r0, [r1, #0xB4]            @ [r7 + 0x10B4]
        vmov.f32 s0, s16
        ldr r0, [r4]
        bl 0x1B1818
    skip:
        add r4, r4, #4
        b inner
    next:
        add sb, sb, #4
        cmp sb, #0x15C
        bne outer
        vpop {{d8}}
        pop {{r4, r5, r6, r7, r8, sb, sl, pc}}
    hex:                                @ from the scene update (was `ldr r0, [r8]` before `bl 0x21BB48`)
        ldr ip, =0x{FLAG:X}
        ldr r0, [ip]
        subs r0, r0, #1                 @ Z: the last frame went through the gate at 60
        str r0, [ip, #0x24]             @ HSTEP
        ldr r1, [ip, #0x20]
        eoreq r1, r1, #1                @ at 60: run the script on every other update
        movne r1, #1                    @ at 30 (or the game's own 60): every update
        str r1, [ip, #0x20]             @ HPAR
        cmp r0, #1
        strne r1, [ip, #0x28]           @ HNEXT (not while the game runs at 60 by itself)
        mov r0, #2
        str r0, [ip]                    @ gate open
        cmp r1, #0                      @ Z set = skip the script VM on this update
        ldr r0, [r8]                    @ moved instruction
        bx lr
        .ltorg"""

# Input: the script sees presses as edges made by the input task (0x15D2A0 -> 0x1BB3EC, once per update: current
# 0x2DD1AC vs previous 0x2DD8D4). A press seen first on an update that skips the script was lost. On those updates
# the input read is skipped (state kept), so the next script update sees the edge against the state of the previous
# script update, as in the original. The cave sits in a block freed by packing the scene update 0x1763DC itself in
# place (compact.py, code.bin mode COMPACT_CRO=0; code.bin's first page 0x100000 must stay unpatched: emu3ds finds
# the page table by it).
SCENE = (0x1763DC, 0x17668C)
IN_SRC = f"""
        ldr ip, =0x{HNEXT:X}
        ldr r0, [ip]
        cmp r0, #0
        beq 0x1BB3EC                    @ normal input read (tail call)
        mov r0, #0
        str r0, [ip]                    @ consumed
        bx lr
        .ltorg"""


def hex_words():
    """HEX60 words {addr: (orig, new)}: 0x1633AC rewritten (one loop + cave), the scene update packed and hooked,
    the input skip."""
    from cdis import word
    import compact
    w = assemble(HEX_LO, HEX_SRC)
    assert max(w) < HEX_HI, f"HEX60: {len(w)} words for {(HEX_HI - HEX_LO) // 4}"
    # the cave label: everything before it assembles to the same words plus its own literal (=FLAG)
    hexcave = HEX_LO + 4 * (len(assemble(HEX_LO, HEX_SRC.split("    hex:")[0] + "        .ltorg")) - 1)
    assert w[hexcave] & 0xFFFFF000 == 0xE59FC000, "HEX60: cave label"
    out = {a: (word(a), w.get(a, 0xE320F000)) for a in range(HEX_LO, HEX_HI, 4)}
    C0 = compact.load(0)
    packed, free = C0.compact(*SCENE)
    new = {a: packed.get(a, (word(a), word(a)))[1] for a in range(*SCENE, 4)}
    # the script VM call after packing: `ldr r0, [r8]` + `bl 0x21BB48`
    site = [a for a in new if new[a] == 0xE5980000 and new[a + 4] == branch(0xEB000000, a + 4, 0x21BB48)]
    assert len(site) == 1, "HEX60: script VM call site"
    a = site[0]
    new[a] = branch(0xEB000000, a, hexcave)                       # ldr r0, [r8] -> bl hex
    new[a + 4] = (new[a + 4] & 0x0FFFFFFF) | 0x10000000           # bl 0x21BB48 -> blne
    lo, hi = max(free, key=lambda b: b[1] - b[0])
    incave = assemble(lo, IN_SRC)
    assert max(incave) < hi, "HEX60: input cave"
    new.update(incave)
    for x, v in new.items():
        if v != word(x):
            out[x] = (word(x), v)
    out[0x15D2B4] = (word(0x15D2B4), branch(0xEB000000, 0x15D2B4, lo))          # bl 0x1BB3EC -> bl input cave
    return out


# Proportional Latin text (2026-12-15, `IE_TEXTW=0` = off; IE2 twins in ie2_match.py). The text layout function
# (IE1 0xAB7D24, method +8 of the text manager vtable) places one glyph per character with advance sl. When the font
# has a fixed pitch sb > 0 (the duel panel's team-name boxes and "Condicion para ganar" text, other boxes), every
# character takes sb (10) even if its glyph is 2-7 wide: made for full-width Japanese, it spreads the translation's
# Latin text out and wraps or cuts long names. The fan translation's own variable width only runs for callers that
# pass r2 = -1/-2 (an argument the original ignores), so these callers were left fixed. TEXTW, on `movgt sl, sb`:
# for single-byte characters and the translation's two-byte Latin glyphs (lead byte < 0x88), the advance becomes the
# glyph width (r0, from 0xA897E0) + 1 with font 0 ([mgr+0x24]), width/2 + 1 with the small font 1 (drawn smaller,
# same width units), capped at sb. Digits, '/' and ':' keep the fixed pitch (number columns).
# NAMEK: the duel panel's two team names (IE1 calls 0xBB5E50 / 0xBB5EF8) are drawn with the small font 1 instead of
# font 0, so a long name ("Los Virtuosos del Gol") fits its box: the cave sets [mgr+0x24] = 1 (font) and
# [mgr+0x28] = 10 (pitch override, so TEXTW spaces it) around the call and restores both (set once, never rewritten).
TEXTW = os.environ.get("IE_TEXTW", "1") == "1"
NAMEK_SAVE = FLAG + 0x40       # NAMEK: manager's font, caller's lr, manager, manager's pitch


def textw_src(site, done):
    """Cave for the `movgt sl, sb` at site (flags from `cmp sb, #0`): site + 8 = the variable-width path."""
    return f"""
        ble 0x{site + 8:X}
        mov sl, sb
        ldrb r1, [r4]                   @ current character (r1 is reloaded after the join)
        cmp r1, #0x88
        bhs 0x{done:X}
        sub r1, r1, #0x2F
        cmp r1, #0x0C                   @ '/', '0'-'9', ':' keep the fixed pitch
        blo 0x{done:X}
        ldr r1, [r5, #0x24]             @ font
        cmp r1, #1
        addne sl, r0, #1                @ font 0: glyph width + 1
        asreq sl, r0, #1
        addeq sl, sl, #1                @ font 1: width / 2 + 1
        cmp sl, sb
        movgt sl, sb
        b 0x{done:X}"""


# Called (bl) in place of a `vcvt.s32.f32 s0, s0` of the layout's slot-relative draw position: round toward minus
# infinity (FPSCR RMode for one vcvtr, then restored); r0 is free at both sites. See ie2_match HOOKS["FLOOR"].
FLOOR_SRC = """
        vmrs r0, fpscr
        push {r0}
        bic r0, r0, #0xC00000
        orr r0, r0, #0x800000           @ RMode 10: toward minus infinity
        vmsr fpscr, r0
        vcvtr.s32.f32 s0, s0
        pop {r0}
        vmsr fpscr, r0
        bx lr"""


def ligw_src(width_path, cell_path):
    """Cave at the layout's `ldr r3, =0x264094; b <v3.2 cell path>` for codes >= 0x88: small-font text outside
    v3.2's -1 marker and text mode 1 takes the width path instead (see ie2_match HOOKS["LIGW"])."""
    return f"""
        ldr r1, [sp, #0xA4]
        cmn r1, #1
        beq 1f
        ldrb r1, [r5, #0x24]
        cmp r1, #1                      @ small font only
        bne 1f
        ldr r1, =0x2A16D8
        ldr r1, [r1]
        ldr r3, =0xFFF11088
        sub r1, r1, r3
        ldr r1, [r1]
        cmp r1, #1                      @ v3.2 text mode 1: as before
        bne 0x{width_path:X}            @ width path, r0 = glyph width
    1:  ldr r3, =0x264094
        b 0x{cell_path:X}
        .ltorg"""


def namek_src(r1, panel=None):
    """Cave called (bl) in place of `blx ip` (ip = layout method, r0 = text manager, r1 = r1 literal of the site).
    panel (IE2): address of a word set to 1 during the call (ie2_match PANEL)."""
    on = f"ldr r1, =0x{panel:X}; mov lr, #1; str lr, [r1]" if panel else ""
    off = f"ldr r2, =0x{panel:X}; mov r3, #0; str r3, [r2]" if panel else ""
    return f"""
        ldr r1, =0x{NAMEK_SAVE:X}
        str lr, [r1, #4]
        str r0, [r1, #8]
        ldr lr, [r0, #0x24]
        str lr, [r1]
        ldr lr, [r0, #0x28]
        str lr, [r1, #0xC]
        mov lr, #1
        str lr, [r0, #0x24]             @ small font
        mov lr, #10
        str lr, [r0, #0x28]             @ pitch 10 (IE1 callers set it, IE2's leave 0): TEXTW sets the advance
        {on}
        ldr r1, =0x{r1:X}
        blx ip                          @ stack arguments untouched
        ldr r1, =0x{NAMEK_SAVE:X}
        ldr r2, [r1, #8]
        ldr r3, [r1]
        str r3, [r2, #0x24]             @ font back
        ldr r3, [r1, #0xC]
        str r3, [r2, #0x28]             @ pitch back
        {off}
        ldr pc, [r1, #4]
        .ltorg"""


if TEXTW:
    HOOKS["TEXTW"] = (0xAB834C, 0xC1A0A009, "b", textw_src(0xAB834C, 0xAB8438))
    HOOKS["NAMEK"] = (0xBB5E50, 0xE12FFF3C, "bl", namek_src(0xC24E98))
    ENTRIES["NAMEK2"] = (0xBB5EF8, 0xE12FFF3C, "bl", "NAMEK", 0)
    HOOKS["FLOOR"] = (0xAB856C, 0xEEBD0AC0, "bl", FLOOR_SRC)          # status screen, see ie2_match FLOOR/LIGW
    ENTRIES["FLOOR2"] = (0xAB8584, 0xEEBD0AC0, "bl", "FLOOR", 0)
    # HOOKS["LIGW"] = (0xAB8430, 0xE51F3250, "b", ligw_src(0xAB8360, 0xC20ED8))   # tried in IE2, off (see there)


OPS = {"bl": 0xEB000000, "b": 0xEA000000}
OPS.update({"bl" + c: (i << 28) | 0x0B000000 for i, c in enumerate("eq ne cs cc mi pl vs vc hi ls ge lt gt le".split())})


_BLOCKS = []


def cro_blocks():
    """Free blocks in ina_main1 made by compact.py (nops removed in place): [[lo, hi, func_lo, func_hi]],
    smallest first. Only caves hooked from ina_main1 go there (the CRO is mapped only while IE1 runs)."""
    if not _BLOCKS:
        import compact as C
        fs = [f for f in C.funcs() if f < C.THI] + [C.THI]
        for lo, hi in zip(fs, fs[1:]):
            try:
                _, free = C.compact(lo, hi)
            except Exception:
                continue
            _BLOCKS.extend([a, b, lo, hi] for a, b in free if b - a >= 16)
        _BLOCKS.sort(key=lambda b: b[1] - b[0])
    return _BLOCKS


def layout():
    """-> (cave words {addr: word}, hooks {name: (addr, orig, new)}, compacted functions {(lo, hi)})"""
    caves, hooks, free, start = {}, {}, [[PAD, PAD_END]], {}
    used, taken = set(), set()
    pinned = ([a for a, *_ in HOOKS.values()] + [a for a, *_ in ENTRIES.values()] + list(WORDS) + list(LIVE_WORDS)
              + [a + 4 * i for a, o, _ in REWRITES.values() for i in range(len(o))])
    for name, (addr, orig, how, src) in HOOKS.items():
        for k, v in start.items():
            src = src.replace(f"@@{k}@@", f"0x{v:X}")
        words = None
        for area in free:
            words = assemble(area[0], src)
            if max(words) + 4 <= area[1]:
                at = area[0]
                area[0] = max(words) + 4
                break
            words = None
        if words is None and M1[0] <= addr < M1[1]:
            for blk in cro_blocks():
                if blk[0] in taken or any(blk[2] <= x < blk[3] for x in pinned):
                    continue
                words = assemble(blk[0], src)
                if max(words) + 4 <= blk[1]:
                    at = blk[0]
                    taken.add(blk[0])
                    used.add((blk[2], blk[3]))
                    break
                words = None
        if words is None:
            raise SystemExit(f"no room for cave {name}")
        caves.update(words)
        hooks[name] = (addr, orig, branch(OPS[how], addr, at))
        start[name] = at
    for name, (addr, orig, how, cave, off) in ENTRIES.items():
        hooks[name] = (addr, orig, branch(OPS[how], addr, start[cave] + off))
    subst = {f"CAVE_{k}": f"0x{start[c] + o:X}" for k, (c, o) in CAVE_OFFSETS.items()}
    for name, (addr, origs, src) in REWRITES.items():
        words = assemble(addr, src.format(**subst))
        assert len(words) == len(origs), f"rewrite {name}: {len(words)} words for {len(origs)}"
        for i, o in enumerate(origs):
            hooks[f"{name}+{4 * i:X}"] = (addr + 4 * i, o, words[addr + 4 * i])
    return caves, hooks, used


def patches():
    """-> {addr: (orig, new)} for every word (code.bin caves have orig 0)."""
    caves, hooks, used = layout()
    from cdis import word
    import compact as C
    p = {}
    for lo, hi in sorted(used):                 # functions packed in place to make room for a cave
        p.update(C.compact(lo, hi)[0])
    for a, w in caves.items():
        p[a] = (word(a) if M1[0] <= a < M1[1] else 0, w)
    for a, o, n in hooks.values():
        p[a] = (o, n)
    p.update(WORDS)
    if HEX60:
        p.update(hex_words())
    if LIVE60:
        p.update(LIVE_WORDS)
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
