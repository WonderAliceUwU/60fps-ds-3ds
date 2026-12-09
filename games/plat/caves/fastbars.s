@ Pokemon Platinum (US), optional extra: HP and EXP bars move twice as fast in battle.
@ Assemble:  tools/asm.py asm 023DF300 -f games/plat/caves/fastbars.s
@ The battle tasks (overlay 16) Task_UpdateHPGauge 0x02262988 / Task_UpdateExpGauge 0x022629DC call
@ Healthbox_DrawHPBar 0x022674F8 / Healthbox_DrawExpBar 0x02267560 (Thumb, r0 = healthbox) once per
@ step until they return -1 (done: they then apply the final HP/EXP, so never call again after -1).
@ The call sites (0x022629AA, 0x02262A28) become blx to these entries: call once more unless done.
@ Independent of the 60 fps codes (own conditional AR codes, applied only while overlay 16 is there).
hp:
    ldr   r12, litHP
    b     twice
exp:
    ldr   r12, litEXP
twice:
    stmfd sp!, {r4, r5, r6, lr}
    mov   r4, r0
    mov   r5, r12
    blx   r5
    cmn   r0, #1
    ldmeqfd sp!, {r4, r5, r6, pc}
    mov   r0, r4
    blx   r5
    ldmfd sp!, {r4, r5, r6, pc}
litHP:  .word 0x022674F9
litEXP: .word 0x02267561
