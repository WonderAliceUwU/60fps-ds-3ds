@ Spider-Man 3, 60 fps: animation clock at the original speed.
@ Assemble:  tools/asm.py asm 023DFB00 -f games/sm3/caves/anim.s   (0x023DFB00-0x023DFB27)
@ Patch site: 0x0205BA98 "b 0x023DFB00" (was `mov r1, #4`).
@ 0x0205BA94 is the per-step animation update wrapper: ldr ip, =0x0205BAA4, mov r1, #4, bx ip.
@ 0x0205BAA4(anim, r1) adds r1 to the animation time [anim+0x18] (quarter frames: frame = time >> 2)
@ and handles the end/loop. It is called once per game step for every animated object, with no
@ interval scaling, so at 60 every animation and every animation event (attack windows, state ends
@ such as the web-pull wind-up 479) ran twice as fast. With the 60 fps code on (interval 1 and limiter
@ enabled) advance 2 quarter frames per step. Cutscenes (limiter off) keep 4, as in the original.
anim_step:
    mov   r1, #4
    ldr   r2, litA
    ldr   r3, [r2]
    cmp   r3, #1
    bne   1f
    ldrb  r3, [r2, #4]
    cmp   r3, #0
    movne r1, #2
1:  bx    r12
litA: .word 0x02134C70
