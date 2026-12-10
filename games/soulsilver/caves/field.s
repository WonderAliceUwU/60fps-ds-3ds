@ Pokemon SoulSilver (US), 60 fps: per-step clocks of the overworld at the original speed while the
@ gate flag (0x023DF0F0, written by gate.s) is set. Same functions as Platinum (found by signature,
@ notes/sigfind.py). Assemble:  tools/asm.py asm 023DF060 -f games/soulsilver/caves/field.s
@ Thumb sites call the ARM entries with blx and they return with bx lr, the two entry hooks (functions
@ that push no lr) jump back with a register the function sets later anyway. Uses r12 (+ noted regs).

@ 0x023DF060 Sprite_UpdateAnim 0x020249B0 (2D cell anims), site 0x020249B2 (was adds r2,r0,#0 + adds r2,#0xec)
sprite:
    ldr   r12, litFlag
    ldrb  r12, [r12]
    cmp   r12, #0
    movne r1, r1, asr #1
    adds  r2, r0, #0xec
    bx    lr
@ 0x023DF078 billboard GetAndAdvanceAnim 0x020243A4 (overworld characters), site 0x020243A6
@ (was adds r5,r0,#0 + adds r4,r1,#0)
billboard:
    ldr   r12, litFlag
    ldrb  r12, [r12]
    cmp   r12, #0
    movne r1, r1, asr #1
    mov   r5, r0
    mov   r4, r1
    bx    lr
@ 0x023DF094 Easy3DAnim_UpdateLooped 0x02018124, site 0x02018126 (was adds r4,r0,#0 + ldr r0,[r4,#8])
easy3d:
    ldr   r12, litFlag
    ldrb  r12, [r12]
    cmp   r12, #0
    movne r1, r1, asr #1
    mov   r4, r0
    ldr   r0, [r4, #8]
    bx    lr
@ 0x023DF0B0 MovementAction_InitWalk 0x020624CC (every map object: player, NPCs, scripted moves, r2 distance
@ per step fx32, r3 duration in steps), site 0x020624D4 (was adds r6,r2,#0 + adds r7,r3,#0): at 60 the
@ distance per step is halved and the duration doubled. Only at 60, so event walks at 30 are untouched.
walk:
    ldr   r12, litFlag
    ldrb  r12, [r12]
    cmp   r12, #0
    mov   r6, r2
    mov   r7, r3
    movne r6, r2, asr #1
    movne r7, r3, lsl #1
    bx    lr
@ 0x023DF0D0 MovementAction_InitWalkOnSpot 0x020627B0 (wall bump, turning in place) stores duration+1
@ steps: at 60 twice that. Site 0x020627C2 (was adds r1,r6,#1 + strh r1,[r0,#2]). Uses r1.
spot:
    add   r1, r6, #1
    ldr   r12, litFlag
    ldrb  r12, [r12]
    cmp   r12, #0
    movne r1, r1, lsl #1
    strh  r1, [r0, #2]
    bx    lr
litFlag: .word 0x023DF0F0
