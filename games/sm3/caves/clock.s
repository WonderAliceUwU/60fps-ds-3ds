@ Spider-Man 3, 60 fps: game clock 0x02137224 at 30 Hz.
@ Assemble:  tools/asm.py asm 023DFB70 -f games/sm3/caves/clock.s   (0x023DFB70-0x023DFBAB)
@ Patch site: 0x0204D54C "bl 0x023DFB70" (was `add r2, r2, #1`).
@ 0x02137224 is a step clock (+1 per step in the world update 0x0204D52C) used as "now" by 70+
@ functions for timestamp windows, e.g. the wall double-tap Up jump (0x02071980: tap time
@ [player+0x2E4] + window [0x020CC640] (7) >= now). Not interval scaled, so at 60 every such window
@ was half as long in real time. With the 60 fps code on (interval 1, limiter enabled) the clock
@ only advances on even G. r2 = clock value, r1 = its address and r0 = next call argument (kept), uses r3/r12.
clock_step:
    ldr   r3, litT
    ldr   r12, [r3]
    cmp   r12, #1
    bne   1f
    ldrb  r12, [r3, #4]
    cmp   r12, #0
    beq   1f
    ldr   r12, litG
    ldr   r12, [r12]
    tst   r12, #1
    bxne  lr
1:  add   r2, r2, #1
    bx    lr
litT: .word 0x02134C70
litG: .word 0x02133CB8
