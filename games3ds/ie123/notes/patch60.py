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

# plain word patches: address: (original, new)
WORDS = {
    0xC18BE4: (0x8A00003D, 0xEA00003D),  # ina_main1 main loop: allow delta = 1
    0xAD87FC: (0xE1560000, 0xE15600C0),  # field walk: cmp r6, r0       -> cmp r6, r0, asr #1
    0xAD8800: (0xC1A06000, 0xC1A060C0),  # field walk: movgt r6, r0     -> movgt r6, r0, asr #1
}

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
