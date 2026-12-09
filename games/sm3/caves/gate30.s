@ Spider-Man 3, 60 fps: run the touch pipeline and the character push-apart at the original 30 Hz.
@ Assemble:  tools/asm.py asm 023DFE1C -f games/sm3/caves/gate30.s
@ Patch sites: 02087FA0 "bl 0x023DFE1C" (A), 02045708 "b 0x023DFE7C" (B), 020488A4 "bl 0x023DFEA4" (C).
@ A is padded to 0x60 bytes so B and C keep fixed addresses if A changes.
@
@ G = global step counter 0x02133CB8. Gating applies only while the limiter enable byte
@ (0x02134C74 = G + 0xFBC) is set (gameplay). With the limiter off (cutscenes and menus,
@ natively 60 in the original) everything runs every step, as in the original.
@ Step order: game logic (sees G = k) ... touch sample (G = k) ... G++ ... VBlank sync.
@ A 30 fps step is a pair of 60 fps steps (odd k, even k+1):
@   - touch sample on even G and gesture manager on the next (odd) G, with the same samples, thresholds and
@     counters as at 30 Hz. Attacks start on odd steps.
@   - push-apart: player (updated first in a step) on even G, every other character on odd G.
@     At 30 the player's check sees both its substeps of the previous step and the other
@     character's check sees both substeps of the current one. This keeps that order.

@ --- A: push-apart 0x02087F98(self r4, other r1). Replaces `ldrb r0,[r4,#0x21]` at 0x02087FA0.
@ returning r0 = 0 makes the caller return without pushing.
push_gate:
    ldr   r0, =0x02133CB8
    ldrb  r12, [r0, #0xFBC]
    cmp   r12, #0
    beq   1f
    ldr   r12, [r4]
    ldr   r0, =0x0211C08C          @ player vtable
    cmp   r12, r0
    ldr   r0, =0x02133CB8
    ldr   r0, [r0]
    eoreq r0, r0, #1               @ player: flip parity
    tst   r0, #1
    moveq r0, #0                   @ skip: others on even G, player on odd G
    bxeq  lr
1:  ldrb  r0, [r4, #0x21]
    bx    lr
    .ltorg
    .org 0x60

@ --- B: touch-gesture manager 0x02045708 (stroke tracker 0x0204900C, hold counter +0xA8,
@ countdowns). Its first instruction (push {r3,r4,lr}) becomes `b gest_gate`. Runs on odd G.
gest_gate:
    ldr   r12, =0x02133CB8
    ldrb  r12, [r12, #0xFBC]
    cmp   r12, #0
    beq   2f
    ldr   r12, =0x02133CB8
    ldr   r12, [r12]
    tst   r12, #1
    bxeq  lr
2:  push  {r3, r4, lr}
    b     0x0204570C

@ --- C: touch sample 0x020486EC(r0, r1 = touch state, r2 = point), call at 0x020488A4.
@ Runs on even G. Skipped steps only clear the one-step edges (+0xA release, +0xB press),
@ so they last one step, as at 30.
input_gate:
    ldr   r12, =0x02133CB8
    ldrb  r12, [r12, #0xFBC]
    cmp   r12, #0
    beq   0x020486EC
    ldr   r12, =0x02133CB8
    ldr   r12, [r12]
    tst   r12, #1
    beq   0x020486EC
    mov   r12, #0
    strb  r12, [r1, #0xA]
    strb  r12, [r1, #0xB]
    bx    lr
    .ltorg
