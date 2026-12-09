@ Pokemon Platinum (US), 60 fps gate, battle part (part of the main "60 FPS" codes, inert unless the
@ optional extra "Battles at 60" writes ENABLE every frame).
@ Assemble:  tools/asm.py asm 023DF260 -f games/plat/caves/battlegate.s
@ Reached by `b` from gate.s when the step is not a free-overworld step: r0 = 0, r1 = FieldSystem.
@ 60 (r0 = 1) only if ENABLE (written as 8 every frame by the extra) is not 0: it counts down by 1 per
@ step, so turning the extra off takes effect within 8 steps. (Clearing it every step failed: a step
@ that overruns a frame can be followed by a gate in the same frame, before the cheat engine rewrites it.), the field's child application is the battle (template.main
@ ApplicationMain_Battle 0x0203D1BD) in BATTLE_STATE_MAIN (procState 9: not the intro, link sync,
@ evolution), and the battle_anim overlay 12 is loaded (it is unloaded for the in-battle bag/party
@ menus, which stay at 30). Writes BFLAG, counts steps in STEP (parity for the battle caves). Back to gate 1:.
battle:
    ldr   r2, litEn
    ldrb  r3, [r2]
    subs  r12, r3, #1
    strgeb r12, [r2]            @ ENABLE counts down per step: the extra writes 8 every frame
    ldrb  r12, [r2, #2]
    add   r12, r12, #1
    strb  r12, [r2, #2]         @ STEP counter (0x023DF0F3)
    cmp   r3, #0
    beq   9f
    ldr   r2, [r1]              @ FieldSystem.processManager
    cmp   r2, #0
    beq   9f
    ldr   r2, [r2, #4]          @ child application
    cmp   r2, #0
    beq   9f
    ldr   r3, [r2, #4]          @ template.main
    ldr   r12, litBattle
    cmp   r3, r12
    bne   9f
    ldr   r3, [r2, #0x14]       @ procState
    cmp   r3, #9                @ BATTLE_STATE_MAIN
    bne   9f
    ldr   r2, litOv12
    ldr   r3, [r2]
    ldr   r12, litOv12w
    cmp   r3, r12               @ overlay 12 (battle_anim) loaded
    moveq r0, #1
9:  ldr   r2, litEn
    strb  r0, [r2, #1]          @ BFLAG (0x023DF0F2): 1 = battle step at 60
    b     0x023DF040            @ gate.s 1:
litEn:     .word 0x023DF0F1
litBattle: .word 0x0203D1BD
litOv12:   .word 0x0221FC24
litOv12w:  .word 0x29007809
