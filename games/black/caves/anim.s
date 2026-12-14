@ Sub-frame interpolation of NNS G3D joint animations (ARM, at 0x023DE800).
@ Scenes such as the gift box at the start of the game play 30 fps animations at 60 Hz by advancing the
@ animation frame (fx32, anim object +0) by 0x800 per frame. The joint calc (arm9 0x0206EB7C) uses only
@ the whole frame, so the model changes every other frame. jnt_wrap replaces that calc in the anim
@ format table (arm9 0x020A8224, patched by field.s "patch"): with a fractional frame it evaluates
@ frames F and F+1 and blends the result (scale, rotation matrix, translation) by the fraction.
@ Whole frames (every other scene) and the last frame of the animation go straight to the original.
@ in: r0 = NNSG3dJntAnmResult (0x58 bytes: flag, 21 words), r1 = anim object, r2 = node index.
@ The animation frame is put back before returning: timing is untouched.
@ Fixed entry points (field.s patches use these addresses)
    b jnt_wrap
    b trk_1c
    b trk_20
    b trk_24

jnt_wrap:
    ldr r3, [r1]
    movs r12, r3, lsl #20
    ldreq r12, =0x0206EB7C
    bxeq r12
    push {r4, r5, r6, r7, r8, lr}
    sub sp, sp, #0x58
    mov r4, r0
    mov r5, r1
    mov r6, r2
    mov r7, r3
@ next whole frame, and the number of frames of the animation (resource +4, u16)
    mov r8, r3, lsr #12
    add r8, r8, #1
    ldr r0, [r5, #8]
    ldrh r0, [r0, #4]
    cmp r8, r0
    mov r8, r8, lsl #12
    bge jnt_single
@ the result may arrive pre-filled: give the second evaluation the same starting contents
    mov r0, #0
jnt_copy:
    ldr r1, [r4, r0]
    str r1, [sp, r0]
    add r0, r0, #4
    cmp r0, #0x58
    blt jnt_copy
    mov r0, r4
    mov r1, r5
    mov r2, r6
    ldr r12, =0x0206EB7C
    blx r12
    str r8, [r5]
    mov r0, sp
    mov r1, r5
    mov r2, r6
    ldr r12, =0x0206EB7C
    blx r12
    str r7, [r5]
@ same flags (which fields are valid) or keep frame F as it is
    ldr r0, [r4]
    ldr r1, [sp]
    cmp r0, r1
    bne jnt_done
    mov r8, r7, lsl #20
    mov r8, r8, lsr #20
    mov r0, #4
jnt_lerp:
    ldr r1, [r4, r0]
    ldr r2, [sp, r0]
    sub r2, r2, r1
    smull r2, r3, r8, r2
    mov r2, r2, lsr #12
    orr r2, r2, r3, lsl #20
    add r1, r1, r2
    str r1, [r4, r0]
    add r0, r0, #4
    cmp r0, #0x58
    blt jnt_lerp
jnt_done:
    add sp, sp, #0x58
    pop {r4, r5, r6, r7, r8, pc}
jnt_single:
    mov r0, r4
    mov r1, r5
    mov r2, r6
    ldr r12, =0x0206EB7C
    blx r12
    b jnt_done

@ Baked camera/object tracks of cutscenes (gift box). Getters arm9 0x02011610 / 0x02011638 / 0x02011660
@ (Thumb) copy entry [(frame >> 12) - base] (12 bytes) of the track at anim +0x1C / +0x20 / +0x24
@ (valid when +0x28 / +0x2C / +0x30 != 0). Anim: +0x0C frames in all, +0x10 frame (fx32, 0x800 per
@ frame in the gift box), +0x14 first frame of the loaded chunk, +0x18 chunk length (10). field.s
@ "patch" turns each getter into "bx pc, nop, ldr pc,[pc,#-4], .word trk_N" (lr kept, returns to the
@ Thumb caller). Here: entry F blended with F+1 by the fraction. F+1 past the chunk (not loaded yet):
@ extrapolate from F-1 instead. F+1 past the end: entry F. Same return value (1, 0 = no track).
trk_1c:
    mov r12, #0x1C
    b trk
trk_20:
    mov r12, #0x20
    b trk
trk_24:
    mov r12, #0x24
trk:
    add r3, r12, #0xC
    ldr r3, [r0, r3]
    cmp r3, #0
    moveq r0, #0
    bxeq lr
    push {r4, r5, r6, r7, r8, r9, lr}
    ldr r4, [r0, r12]
    ldr r5, [r0, #0x10]
    ldr r6, [r0, #0x14]
    mov r7, r5, asr #12
    sub r7, r7, r6
    add r8, r7, r7, lsl #1
    add r8, r4, r8, lsl #2
    ldmia r8, {r2, r3, r12}
    stmia r1, {r2, r3, r12}
    mov r9, r5, lsl #20
    movs r9, r9, lsr #20
    beq trk_done
@ F+1 past the end of the animation: keep F
    ldr r2, [r0, #0x0C]
    mov r3, r5, asr #12
    add r3, r3, #1
    cmp r3, r2
    bge trk_done
@ r6 = +1: blend towards the next entry, -1: extrapolate away from the previous one
    ldr r2, [r0, #0x18]
    add r3, r7, #1
    cmp r3, r2
    addlt r4, r8, #12
    movlt r6, #1
    blt trk_blend
    cmp r7, #1
    blt trk_done
    sub r4, r8, #12
    mvn r6, #0
trk_blend:
    mov r0, #0
trk_loop:
    ldr r2, [r8, r0]
    ldr r3, [r4, r0]
    sub r3, r3, r2
    mul r3, r6, r3
    smull r3, r12, r9, r3
    mov r3, r3, lsr #12
    orr r3, r3, r12, lsl #20
    add r2, r2, r3
    str r2, [r1, r0]
    add r0, r0, #4
    cmp r0, #12
    blt trk_loop
trk_done:
    mov r0, #1
    pop {r4, r5, r6, r7, r8, r9, pc}
