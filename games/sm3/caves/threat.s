@ Spider-Man 3, 60 fps: mission threat meter at the original speed.
@ Assemble:  tools/asm.py asm 023DFB30 -f games/sm3/caves/threat.s   (0x023DFB30-0x023DFB6B)
@ Patch site: 0x0209822C "bl 0x023DFB30" (was `cmp r0, #0`).
@ Threat sources (class vtable 0x02124FA0, update 0x020981D0, two in the first mission): countdown
@ [obj+0x50] -1 per step, at 0 add [obj+0x48] (5) to the threat (0x02081EE0, value at 0x02136F48)
@ and reload from [obj+0x4C] (30): one tick every 31 steps. Not interval scaled: at 60 the meter
@ filled twice as fast and the first mission failed after ~45 s instead of ~90 s.
@ With the 60 fps code on (interval 1, limiter enabled), on odd G return from 0x020981D0 (it pushed
@ {r4, lr}) before the countdown, so both the decrement and the tick run on even steps (62 steps).
@ Otherwise do the replaced compare and return with its flags.
threat_gate:
    ldr   r12, litT
    ldr   r1, [r12]
    cmp   r1, #1
    bne   1f
    ldrb  r1, [r12, #4]
    cmp   r1, #0
    beq   1f
    ldr   r1, litG
    ldr   r1, [r1]
    tst   r1, #1
    popne {r4, pc}
1:  cmp   r0, #0
    bx    lr
litT: .word 0x02134C70
litG: .word 0x02133CB8
