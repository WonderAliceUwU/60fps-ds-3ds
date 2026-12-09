@ Pokemon Platinum (US), 60 fps: map prop animations (src/overlay005/map_prop_animation.c) at the original speed.
@ Assemble:  tools/asm.py asm 023DF340 -f games/plat/caves/mapprop.s
@ The field map advances every looping prop animation by one whole frame per step
@ (ov5_021D3F10 MapPropAnimationManager update -> ov5_021D3EBC AdvanceFrame, frame += FX32_ONE), so at 60
@ the lake water of Lake Verity (and doors, etc.) ran at twice the speed. A half frame would count the last
@ frame twice for anims with a loop count, so the update is throttled instead: while the gate flag is set
@ it runs every other step (toggle byte 0x023DF0F4, not written by the codes).
@ Site ov5 0x021D1382 `bl 0x021D3F10` -> `blx mapprop` (r0 = manager), patched by overlay.s through the table below
@ (linked from overlay.s, it links on to the battle extra table at 0x023DFC00).
mapprop:
    ldr   r12, litFlag2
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
litFlag2: .word 0x023DF0F0
litMP:    .word 0x021D3F11
    .org 0x40
table:
    .word 0x021D1380, 0xF0026D28, 0xF20D6D28, 0
    .word 0x021D1384, 0x2002FDC5, 0x2002EFDE, 0
    .word 1, 0x023DFC00, 0, 0

@ 0x023DF3B0 walk on spot (wall bump, NPCs turning in place) at the original speed: MovementAction_InitWalkOnSpot
@ 0x02065C64 stores duration+1 (steps), the player bumped twice as often at 60. At 60 it stores 2*(duration+1).
@ Site 0x02065C76 (Thumb blx, was adds r1,r6,#1 + strh r1,[r0,#2]). Uses r1, r12.
    .org 0x70
spot:
    add   r1, r6, #1
    ldr   r12, litFlag3
    ldrb  r12, [r12]
    cmp   r12, #0
    movne r1, r1, lsl #1
    strh  r1, [r0, #2]
    bx    lr
litFlag3: .word 0x023DF0F0
