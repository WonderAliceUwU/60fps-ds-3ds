@ Pokemon SoulSilver (US), 60 fps: CPU load fallback, reached from gate.s with r0 = 1 if the step may run
@ at 60. Assemble:  tools/asm.py asm 023DF280 -f games/soulsilver/caves/load.s
@ A step at 60 must fit in one frame, or the game runs in slow motion (logic rescaled for 1 frame per step).
@ With a following Pokemon the step is close to a whole frame. So: measure how long this step took (lines
@ since the VBlank that started it, from VCOUNT, or "overran" if gSystem.frameCounter != 0). Heavy = more
@ than 255 of 263 lines. H keeps the last 8 results: 6 or more heavy -> force 30 (M = 1). Back to 60 after
@ 60 light steps in a row (streak L). Light scenes have one isolated overrun per tile (map work) and do not
@ trigger it. Then FLAG = r0 (0 when forced) and r0 |= frameCounter, as the original check wants.
@ Bytes (not written by codes): FLAG 0x023DF0F0, H 0x023DF0F5, M 0x023DF0F6, L 0x023DF0F7.
@ Uses r1-r3, r12, r5-r6 saved on the stack.
load:
    ldr   r12, litFlagL
    ldr   r1, [r4, #0x30]       @ gSystem.frameCounter
    cmp   r1, #0
    movne r2, #0x200            @ overran a frame: heavy
    bne   2f
    mov   r3, #0x04000000
    ldrh  r2, [r3, #6]          @ VCOUNT
    subs  r2, r2, #192          @ the step started at the VBlank (line 192)
    addlt r2, r2, #256
    addlt r2, r2, #7            @ 263 lines per frame
2:  cmp   r2, #255
    movle r2, #0
    movgt r2, #1
    ldrb  r3, [r12, #5]
    orr   r3, r2, r3, lsl #1
    and   r3, r3, #0xFF
    strb  r3, [r12, #5]         @ H, newest result in bit 0
    stmfd sp!, {r5, r6}
    mov   r5, #0                @ r5 = heavy steps among the last 8
5:  movs  r3, r3, lsr #1
    adc   r5, r5, #0
    bne   5b
    ldrb  r6, [r12, #7]         @ L: light steps in a row
    cmp   r2, #0
    addeq r6, r6, #1
    movne r6, #0
    cmp   r6, #255
    movgt r6, #255
    strb  r6, [r12, #7]
    ldrb  r2, [r12, #6]         @ M: 1 = forced 30
    cmp   r5, #6
    movge r2, #1
    cmp   r6, #60
    movge r2, #0
    strb  r2, [r12, #6]
    ldmfd sp!, {r5, r6}
    cmp   r2, #0
    movne r0, #0
    strb  r0, [r12]             @ FLAG: 1 = this step runs at 60
    orr   r0, r0, r1            @ != 0: skip the extra wait
    b     0x023DF1A8            @ ovpatch (caves/overlay.s)
litFlagL: .word 0x023DF0F0
