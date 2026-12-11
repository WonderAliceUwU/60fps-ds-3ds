@ Pokemon SoulSilver (US), 60 fps: more per-step clocks of map objects (cave source for the main codes,
@ continues caves/field.s). Assemble:  tools/asm.py asm 023DFC00 -f games/soulsilver/caves/field2.s
@ Map objects run every step while the gate flag (0x023DF0F0) is set, so their own counters must count
@ twice as many steps. Uses r1, r12.

@ 0x023DFC00 movement action Delay (7 variants, movement scripts in cutscenes: wait N steps), init
@ 0x02062D54 stores N to the action data, the update (0x02062D6C) counts it down and ends one step after 0:
@ N + 1 steps. At 60: 2N + 1. Site 0x02062D60 (was str r4,[r0] + adds r0,r5,#0).
delay:
    ldr   r12, litFlag
    ldrb  r12, [r12]
    cmp   r12, #0
    mov   r1, r4
    addne r1, r4, r4
    addne r1, r1, #1
    str   r1, [r0]
    mov   r0, r5
    bx    lr
litFlag: .word 0x023DF0F0

@ 0x023DFC28 MovementAction InitJump 0x02062958 (jumps, ledges, hops on the spot, r1 dir, r2 distance per
@ step fx32, r3 duration in steps, stack: height step): at 60 distance/2, duration x2.
@ Site 0x02062968 (was strb r4,[r0,#0xc] + str r6,[r0]). r6, r7 are the function's copies of r2, r3.
jump:
    strb  r4, [r0, #0xC]
    ldr   r12, litFlag2
    ldrb  r12, [r12]
    cmp   r12, #0
    movne r6, r6, asr #1
    movne r7, r7, lsl #1
    str   r6, [r0]
    bx    lr
@ 0x023DFC48 InitJump: height step (halfword, the height table index advances by it per step) /2 at 60.
@ Site 0x0206297C (was ldrh r1,[r2,#0x18] + strh r1,[r0,#8]), between `cmp r6,#0` and its `bne`: keep the
@ flags. Uses r3 (the function keeps its own copy in r7).
jumph:
    mrs   r3, cpsr
    ldrh  r1, [r2, #0x18]
    ldr   r12, litFlag2
    ldrb  r12, [r12]
    cmp   r12, #0
    movne r1, r1, lsr #1
    strh  r1, [r0, #8]
    msr   cpsr_f, r3
    bx    lr
litFlag2: .word 0x023DF0F0
