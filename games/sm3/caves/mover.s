@ Spider-Man 3, 60 fps: make the mover (second integrator at obj+0xB4, update 0x02089748) integrate
@ the same real-time trajectory at interval 1, plus the two step-rate effects around it.
@ Assemble:  tools/asm.py asm 023DFC00 -f games/sm3/caves/mover.s   (0x023DFC00-0x023DFD77)
@ Codes (cave + patch sites) are rebuilt by  games/sm3/notes/build_mover.py
@ Entry points at fixed offsets (.org) and their patch sites:
@   A 0x023DFC00  0x02089770 bl (was `mov r7, r0`)
@   F 0x023DFC30  0x020897E4, 0x020897F0, 0x0208980C, 0x02089818 bl (was `ldr r1, [r5, #0x3c]`)
@   H 0x023DFC58  0x0208A328, 0x0208A428 bl (was `bl 0x02089850`)
@   T 0x023DFC80  0x0202300C bl (was `sub r0, r0, #1`)
@   P 0x023DFCC0  0x0207C518 bl (was `bl 0x02070A38`)
@   S 0x023DFD00  0x0208AF78 bl (was `str ip, [sp, #0x10]`)
@   Y 0x023DFD40  0x0208981C bl (was `ldr r0, [r5, #0x24]`)
@
@ The mover, once per step: a = request/[m+0x30] (+0x4C gravity), v ramps toward +-0x800 at rate
@ |a|*f/256, pos += v*f/256, with f = [m+0x3C] a per-step time factor. At 30 a step is twice as long,
@ so at 60 (limiter enabled and interval 1, i.e. only with the 60 fps code. Cutscenes run with the
@ limiter off and are left alone):
@   F: f -> f/2 (ramp and position), so gravity and per-step requests give the same v(t), x(t).
@   A: requests are doubled before gravity is added: one-shot impulses (launch 0x02022B2C, hit/pull
@      0x0208753C, 0x02050B14, landing bounce 0x0208A28C) must keep their full velocity change.
@   H: the two continuous requests (ground friction 0x0208A328, edge damping 0x0208A428, every step
@      while the condition lasts) are halved, so with A they are back to per-step x 1/2.
@   T: the apex hang (thug state 0x28, 0x02022EB4) counts down [obj+0x310] and f -= 10 once per step:
@      skip it on odd G, so the countdown and the slow-motion ramp last as long as at 30.
@ Mode test: [0x02134C70] interval == 1 and byte [0x02134C74] enable != 0.

@ --- A at 0x023DFC00: r6 = ax, r0 = ay (before gravity). Must leave r7 = ay. r0, r12 free.
dbl_req:
    mov   r7, r0
    ldr   r12, litA
    ldr   r0, [r12]
    cmp   r0, #1
    bxne  lr
    ldrb  r0, [r12, #4]
    cmp   r0, #0
    lslne r6, r6, #1
    lslne r7, r7, #1
    bx    lr
litA: .word 0x02134C70

    .org 0x30
@ --- F at 0x023DFC30: r1 = [r5+0x3C] (f), halved at 60. r0, r12 free.
half_f:
    ldr   r1, [r5, #0x3c]
    ldr   r12, litF
    ldr   r0, [r12]
    cmp   r0, #1
    bxne  lr
    ldrb  r0, [r12, #4]
    cmp   r0, #0
    asrne r1, r1, #1
    bx    lr
litF: .word 0x02134C70

    .org 0x58
@ --- H at 0x023DFC58: tail call 0x02089850(m, dx, dy) with dx, dy halved at 60. r12 free, r3 free
@ (caller-saved).
half_req:
    ldr   r12, litH
    ldr   r3, [r12]
    cmp   r3, #1
    bne   1f
    ldrb  r3, [r12, #4]
    cmp   r3, #0
    asrne r1, r1, #1
    asrne r2, r2, #1
1:  b     0x02089850
litH: .word 0x02134C70

    .org 0x80
@ --- T at 0x023DFC80: in the hang update, r0 = [obj+0x310] > 0. Normally r0 -= 1 and return to the
@ store. At 60 on odd G: return from 0x02022EB4 (it pushed {r4, lr}) without touching counter or f.
hang_gate:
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
1:  sub   r0, r0, #1
    bx    lr
litT: .word 0x02134C70
litG: .word 0x02133CB8

    .org 0xC0
@ --- P at 0x023DFCC0: player attack hit check. 0x0207C50C (player vs one target, per step) starts with
@ `bl 0x02070A38`, which runs the hitbox test 0x01FFC054 and the attack's hit vfunc (launch, punch).
@ At 30 the test sees positions at the start of the step (before the player's own 2 substeps), at 60
@ it ran mid-lunge and hit one 30-fps step early. At 60 run it on even G only. Its result is unused.
hit_gate:
    ldr   r12, litP
    ldr   r2, [r12]
    cmp   r2, #1
    bne   1f
    ldrb  r2, [r12, #4]
    cmp   r2, #0
    beq   1f
    ldr   r2, litPG
    ldr   r2, [r2]
    tst   r2, #1
    bxne  lr
1:  b     0x02070A38
litP:  .word 0x02134C70
litPG: .word 0x02133CB8

    .org 0x100
@ --- S at 0x023DFD00: floor broadphase of the character floor check (vfunc +0x88, 0x0208AF3C). Its
@ query box spans [y - (p + 0x100), y], but a character rests at y = surface - 0x28, so the floor is
@ only found once it sinks 0x28 below rest. The narrowphase 0x0208B2D8 snaps any sinking. At 30 a
@ grounded mover sinks 76 per step (gravity) and touches the floor every step. At 60 it sinks 19, then
@ 57, so contact (friction, vy = 0) came every other step and launched/pulled thugs slid twice as far.
@ At 60 and only for objects in mover mode ([obj+0x22] bit 3), extend the box 0x28 down.
@ Replaces `str ip, [sp, #0x10]` (box height) at 0x0208AF78. r5 = obj, r2/r3 free.
floor_box:
    ldr   r2, litS
    ldr   r3, [r2]
    cmp   r3, #1
    bne   1f
    ldrb  r3, [r2, #4]
    cmp   r3, #0
    beq   1f
    ldrb  r3, [r5, #0x22]
    tst   r3, #8
    addne r12, r12, #0x28
1:  str   r12, [sp, #0x10]
    bx    lr
litS: .word 0x02134C70

    .org 0x140
@ --- Y at 0x023DFD40: gravity term of the y position step. The mover is semi-implicit Euler:
@ v += a*h, then y += v*h. Two half steps give y += 2vh + 3ah^2 where one 30-fps step gives
@ 2vh + 4ah^2, so at 60 a launched thug rose ~30 higher per 30-fps step (apex +340). With gravity
@ on (r8 != 0), use v + dv_g/2 in the position step, dv_g = 0x4C * (f/2) / 256 = this step's gravity
@ velocity change: then two half steps give exactly 2vh + 4ah^2. Replaces `ldr r0, [r5, #0x24]`
@ (v_y) at 0x0208981C. r1 = f/2 (from F), r2 and r12 free.
grav_pos:
    ldr   r0, [r5, #0x24]
    ldr   r12, litY
    ldr   r2, [r12]
    cmp   r2, #1
    bxne  lr
    ldrb  r2, [r12, #4]
    cmp   r2, #0
    cmpne r8, #0
    bxeq  lr
    mov   r2, #0x26
    mul   r2, r1, r2
    add   r0, r0, r2, asr #8
    bx    lr
litY: .word 0x02134C70
