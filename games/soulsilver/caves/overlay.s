@ Pokemon SoulSilver (US), 60 fps: patches inside overlay 1 (field map), applied by the gate every step.
@ Assemble:  tools/asm.py asm 023DF160 -f games/soulsilver/caves/overlay.s
@ AR codes cannot patch overlay code safely (other overlays load at the same addresses), so gate.s
@ ends with `b ovpatch`: each table entry is patched only while the word at its address is either its
@ original or its patched value (= overlay 1 is loaded there). Flag-dependent entries are switched back
@ to the original while the game runs at 30.
@ An entry with address 1 links to another table (address in its 2nd word), 0 ends the table.
@ After a write: clean the D-cache line and invalidate the I-cache line. Keeps r0, uses r1-r3, r12.
@ Per-step field map update ov1 0x021E5FC0 (flags in r4): bit 1 texture anims 0x021EB114, bit 8 map
@ prop anims 0x02204350.

@ 0x023DF160 texture animation (ov1 0x021EB114, water, flowers): a frame lasts `dur` steps (counter
@ [r5+0x16] restarts at 1), so at 60 it is compared with 2*dur.
@ Site 0x021EB140 (Thumb blx, was ldrb r1,[r0,#0x11] + ldrh r0,[r5,#0x16]), then `cmp r1,r0` + `bgt`.
tex:
    ldrb  r1, [r0, #0x11]
    ldr   r12, litFlag
    ldrb  r12, [r12]
    cmp   r12, #0
    movne r1, r1, lsl #1
    ldrh  r0, [r5, #0x16]
    bx    lr
@ 0x023DF17C map prop animations (ov1 0x02204350 manager update -> 0x02204594 AdvanceFrame, +1 frame per
@ step, doors and looping props). While the flag is set the update runs every other step (toggle byte
@ 0x023DF0F4, not written by the codes). Site ov1 0x021E600A `bl 0x02204350` -> `blx mapprop` (r0 =
@ manager).
mapprop:
    ldr   r12, litFlag
    ldrb  r1, [r12]
    cmp   r1, #0
    beq   1f
    ldrb  r1, [r12, #4]
    eor   r1, r1, #1
    strb  r1, [r12, #4]
    cmp   r1, #0
    bxeq  lr
1:  ldr   r12, litMP
    bx    r12

ovpatch:
    ldr   r12, litFlag
    ldrb  r12, [r12]
    adr   r3, table
1:  ldr   r1, [r3], #16          @ r1 = address, r3 -> next entry
    cmp   r1, #0
    beq   9f
    cmp   r1, #1                 @ link entry: continue with the table at its 2nd word
    ldreq r3, [r3, #-12]
    beq   1b
    ldr   r2, [r1]
    stmfd sp!, {r0}
    ldr   r0, [r3, #-12]         @ original
    cmp   r2, r0
    ldrne r0, [r3, #-8]          @ patched
    cmpne r2, r0
    bne   8f                     @ overlay not here
    ldr   r0, [r3, #-4]          @ 1 = flag dependent
    cmp   r0, #0
    beq   2f
    cmp   r12, #0
    ldreq r0, [r3, #-12]         @ flag dependent at 30: want the original
    beq   3f
2:  ldr   r0, [r3, #-8]          @ want the patched value
3:  cmp   r2, r0
    beq   8f
    str   r0, [r1]
    mcr   p15, 0, r1, c7, c10, 1 @ clean D-cache line
    mov   r0, #0
    mcr   p15, 0, r0, c7, c10, 4 @ drain write buffer
    mcr   p15, 0, r1, c7, c5, 1  @ invalidate I-cache line
8:  ldmfd sp!, {r0}
    b     1b
9:  cmp   r0, #0
    bx    lr

litFlag: .word 0x023DF0F0
litMP:   .word 0x02204351
table:
    @ texture anim blx 0x023DF160 at 0x021EB140
    .word 0x021EB140, 0x8AE87C41, 0xE80EF1F4, 0
    @ map prop update blx 0x023DF17C at 0x021E600A (two words around the unaligned site)
    .word 0x021E6008, 0xF01E6800, 0xF1F96800, 0
    .word 0x021E600C, 0x2002F9A1, 0x2002E8B8, 0
    .word 1, 0x023DFC80, 0, 0      @ continues in caves/fxtable.s
