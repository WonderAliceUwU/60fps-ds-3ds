@ Pokemon Platinum (US), 60 fps: patches inside overlay 5 (field map), applied by the gate every step.
@ Assemble:  tools/asm.py asm 023DF100 -f games/plat/caves/overlay.s   
@ AR codes cannot patch overlay code safely (other overlays load at the same addresses), so gate.s
@ ends with `b ovpatch`: each table entry is patched only while the word at its address is either its
@ original or its patched value (= overlay 5 is loaded there). Flag-dependent entries are switched back
@ to the original while the game runs at 30, so values read at init time follow the current rate.
@ An entry with address 1 links to another table (address in its 2nd word), 0 ends the table.
@ After a write: clean the D-cache line and invalidate the I-cache line. Keeps r0, uses r1-r3, r12.

@ 0x023DF100 texture animation (ov5 0x021D5DEC): frame duration 2*dur+1 at 60. The counter is reset to 0
@ on the advancing step, so a frame lasts dur+1 steps: at 60 it must last 2*dur+2 (2*dur was up to 33 %
@ fast on short frames: lake water).
@ Site 0x021D5E0E (Thumb blx, was ldrb r1,[r0,#0x11] + ldrh r0,[r5,#0x16]), then `cmp r1,r0` + `bgt`.
tex:
    ldrb  r1, [r0, #0x11]
    ldr   r12, litFlag
    ldrb  r12, [r12]
    cmp   r12, #0
    movne r1, r1, lsl #1
    orrne r1, r1, #1
    ldrh  r0, [r5, #0x16]
    bx    lr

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
    bne   8f                     @ overlay 5 not here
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
table:
    @ texture anim blx 0x023DF100 at 0x021D5E0E (two words around the unaligned site)
    .word 0x021D5E0C, 0x7C411808, 0xF2091808, 0
    .word 0x021D5E10, 0x42818AE8, 0x4281E978, 0
    @ ov5_021F17B8 scale-pulse effects: per-step rate movs r0,#0x40 -> #0x20 at 60
    .word 0x021F18A0, 0x63602040, 0x63602020, 1
    .word 0x021F1C18, 0x64E02040, 0x64E02020, 1
    @ link to the map prop table (caves/mapprop.s, 0x023DF380), which links on to the optional extra
    @ "Battles at 60" table at 0x023DFC00 (caves/battle.s, zero when it is off)
    .word 1, 0x023DF380, 0, 0
