@ Pokemon SoulSilver (US), 60 fps gate, battle part (part of the main "60 FPS" codes, inert unless the
@ optional extra "Battles at 60" writes ENABLE every frame).
@ Assemble:  tools/asm.py asm 023DF328 -f games/soulsilver/caves/battlegate.s
@ Order per step: gate.s -> bgate (here, 0x023DF330) -> load.s (CPU load fallback, writes FLAG) -> ovpatch
@ (overlay.s). BFLAG (= BCAND and FLAG, after the fallback) is computed by battle.s at the start of the
@ next step (input hook), so it exists only with the extra.
@ Bytes (not written by the codes, except ENABLE and EVENABLE by the extras): ENABLE 0x023DF0F8, BCAND 0x023DF0F9,
@ BFLAG 0x023DF0FA, STEP 0x023DF0FB (BFLAG | STEP << 8 is the halfword at 0x023DF0FA), EVENABLE 0x023DF0FC.
@ ENABLE counts down by 1 per step (the extra writes 8 every frame, so turning it off takes effect within
@ 8 steps. Clearing it every step fails when a step overruns and the next gate comes in the same frame).
@ STEP counts steps (parity for battle.s). A battle step (r0 = 1, BCAND = 1) needs ENABLE, the top
@ application = the field (template.main 0x0203DEBD), its child application (FieldSystem +0
@ processManager, +4 child) = the battle (ApplicationMain_Battle 0x0203E3AD) in BATTLE_STATE_MAIN
@ (procState 9: not the intro, link sync, evolution) and, in the overlay slot 0x0221BE20, the battle_anim
@ overlay 7 (word 0x0221BE24 = 0x29007809) or the command/move menus (overlay 10 there, 0x20D51C06, their
@ presses are taken at once by battle.s `input`, see GAME.md lesson 15). The in-battle bag (overlay 8) and
@ party menus stay at 30.
@ Events (optional extra, byte EVENABLE 0x023DF0FC, a countdown like ENABLE): gate.s passes r1 = 2 for a
@ field task step on the field map (script, dialogue, cutscene, warp), 3 for a free overworld step. With
@ EVENABLE an event step runs at 60 with BCAND = 2: battle.s throttles the field task, SysTasks, fades
@ and sound to even steps (map objects and the field's own tasks run every step, rescaled by FLAG as in
@ the free overworld). A free step gets BCAND = 3: the same except the field task runner and input
@ (fades, the map name banner and the warp-in wipe run outside field tasks and were 2x fast at 60).
@ Uses r1-r3, r12 (r4 = gSystem must stay).
@ Assembled at 0x023DF328: the two overlay words sit in the free gap after load.s, bgate starts at
@ 0x023DF330 (gate.s branches there).
litOv7w:   .word 0x29007809
litOv10w:  .word 0x20D51C06
bgate:
    sub   r2, pc, #0x240        @ 0x023DF338 - 0x240 = ENABLE 0x023DF0F8 (saves a literal: the cave is full)
    ldrb  r3, [r2]
    subs  r12, r3, #1
    strgeb r12, [r2]            @ ENABLE countdown
    ldrb  r12, [r2, #3]
    add   r12, r12, #1
    strb  r12, [r2, #3]         @ STEP
    ldrb  r12, [r2, #4]
    subs  r12, r12, #1
    strgeb r12, [r2, #4]        @ EVENABLE countdown
    movlt r1, #0                @ events not enabled
    movs  r12, r1               @ BCAND = 2: field task step at 60 (throttled like a battle), 3: free
    movne r0, #1
    cmpeq r0, #0
    bne   9f                    @ event step, or free-overworld step: not a battle
    cmp   r3, #0
    beq   9f
    ldr   r1, litApp
    ldr   r1, [r1, #0xC]        @ sApplication current ApplicationManager
    cmp   r1, #0
    beq   9f
    ldr   r3, [r1, #4]          @ r0 = 0 here: used as a temporary
    ldr   r0, litField
    cmp   r3, r0
    bne   8f
    ldr   r1, [r1, #0x1C]       @ FieldSystem
    ldr   r1, [r1]              @ processManager
    cmp   r1, #0
    ldrne r1, [r1, #4]          @ child application
    cmpne r1, #0
    beq   8f
    ldr   r3, [r1, #4]          @ template.main
    ldr   r0, litBattle
    cmp   r3, r0
    bne   8f
    ldr   r3, [r1, #0x14]       @ procState
    cmp   r3, #9                @ BATTLE_STATE_MAIN
    bne   8f
    ldr   r3, litOv
    ldr   r3, [r3]
    ldr   r0, litOv7w
    cmp   r3, r0                @ overlay 7 (battle_anim) loaded
    ldrne r0, litOv10w
    cmpne r3, r0                @ or overlay 10 (command/move menus)
    moveq r12, #1
8:  mov   r0, r12
9:  strb  r12, [r2, #1]         @ BCAND
    b     0x023DF280            @ load.s

litApp:    .word 0x02111860
litField:  .word 0x0203DEBD
litBattle: .word 0x0203E3AD
litOv:     .word 0x0221BE24
