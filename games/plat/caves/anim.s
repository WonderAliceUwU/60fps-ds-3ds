@ Pokemon Platinum (US), 60 fps: animation clocks at the original speed while the gate flag is set.
@ Assemble:  tools/asm.py asm 023DF060 -f games/plat/caves/anim.s
@ Each entry halves the frame delta in r1 (fx32) when FLAG (0x023DF0F0, written by gate.s) is 1, then
@ runs the two Thumb instructions its blx replaced. Called from Thumb with blx, returns with bx lr.
@ Uses r12 only.
@ 0x023DF060 Sprite_UpdateAnim 0x02021E2C, site 0x02021E2E (was adds r2,r0,#0 + adds r2,#0xec)
sprite:
    ldr   r12, litFlag
    ldrb  r12, [r12]
    cmp   r12, #0
    movne r1, r1, asr #1
    adds  r2, r0, #0xec
    bx    lr
@ 0x023DF078 billboard GetAndAdvanceAnim 0x02021804, site 0x02021806 (was adds r5,r0,#0 + adds r4,r1,#0)
billboard:
    ldr   r12, litFlag
    ldrb  r12, [r12]
    cmp   r12, #0
    movne r1, r1, asr #1
    mov   r5, r0
    mov   r4, r1
    bx    lr
@ 0x023DF094 Easy3DAnim_UpdateLooped 0x020171CC, site 0x020171CE (was adds r4,r0,#0 + ldr r0,[r4,#8])
easy3d:
    ldr   r12, litFlag
    ldrb  r12, [r12]
    cmp   r12, #0
    movne r1, r1, asr #1
    mov   r4, r0
    ldr   r0, [r4, #8]
    bx    lr
litFlag: .word 0x023DF0F0
