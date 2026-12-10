@ Pokemon SoulSilver (US), 60 fps: 3D animation clocks whose functions do not push lr.
@ Assemble:  tools/asm.py asm 023DF100 -f games/soulsilver/caves/anim3d.s
@ Entry hooks (8 bytes, Thumb): `ldr rX,[pc,#0]` + `bx rX` + literal = cave address (ARM). The cave runs
@ the replaced instructions, halves the frame delta r1 when FLAG is set and jumps back with a register
@ that the function sets later anyway. Uses r12.
@ 0x023DF100 Easy3DAnim_Update 0x0201815C (was push {r3,r4} + ldr r2,[r0,#8] + ldr r3,[r0,#0xc] +
@ ldr r2,[r2,#8]), back to 0x02018164 via r4 (set at 0x02018166).
easy3d_update:
    stmfd sp!, {r3, r4}
    ldr   r2, [r0, #8]
    ldr   r3, [r0, #0xc]
    ldr   r2, [r2, #8]
    ldr   r12, litFlag
    ldrb  r12, [r12]
    cmp   r12, #0
    movne r1, r1, asr #1
    ldr   r4, litE
    bx    r4
@ 0x023DF128 Simple3D_UpdateAnim 0x020698E8 (was push {r3-r6} + ldr r3,[r0,#0x10] + ldr r6,[r0,#4] +
@ ldr r3,[r3,#8]), back to 0x020698F0 via r4 (set at 0x020698F0).
simple3d:
    stmfd sp!, {r3, r4, r5, r6}
    ldr   r3, [r0, #0x10]
    ldr   r6, [r0, #4]
    ldr   r3, [r3, #8]
    ldr   r12, litFlag
    ldrb  r12, [r12]
    cmp   r12, #0
    movne r1, r1, asr #1
    ldr   r4, litS
    bx    r4
litFlag: .word 0x023DF0F0
litE:    .word 0x02018165
litS:    .word 0x020698F1
