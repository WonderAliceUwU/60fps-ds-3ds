@ Field map at 60 fps by interpolation (ARM, at 0x023DEC00).
@ Hook: the field's function table (ov021 0x021D36B8, [seq][parity]): seq 3 entries 0x021D36D0 (logic
@ UPD 0x02188759) and 0x021D36D4 (draw DRW 0x02188911) point to entry_logic / entry_draw here (ARM, the
@ dispatcher calls them with "blx r2" at 0x02188B86). Data writes only: patching the blx itself crashed
@ when the code was first written while the game was inside that call (return address mid-instruction).
@ The field alternates per frame: parity 0 = logic step, parity 1 = draw.
@ Logic stays at 30 steps/s. On the logic frame this cave also draws, with every map object and the
@ camera put half way between the previous and the new step, then restores them. So the 3D picture
@ changes every frame. The extra draw is skipped when the frame has no time left for it (VCOUNT check
@ against the last measured draw), so heavy scenes never slow the game down.
@ in: r0, r1 = args (r1 = fieldmap). out: r0 = result (the dispatcher does "adds r6,r0,#0" itself).
@ Variables (not written by the codes): PREV 0x023DF400 (64 x 16: x y z inuse), CUR 0x023DF800
@ (64 x 16: x y z written), CAM 0x023DFC00 (prev eye, prev target, cur eye, cur target, written),
@ DT 0x023DFC40 (last draw duration in scanlines), DEND 0x023DFC50 (VCOUNT+1 when the dispatcher returned
@ this frame, 0 = none), TAIL 0x023DFC54 (estimated lines from the dispatcher's return to the VBlank wait).

@ Main loop hook (arm9 0x020051A0 "blx OS_WaitIrq" -> "blx loopend", same length so a return address
@ inside OS_WaitIrq stays valid when the code is first written). Measures the frame's tail: the work
@ after the field (on the bike, map streaming costs ~60 lines there, walking ~8).
@ TAIL = max(new tail, TAIL - 4): a spike is remembered for a while.
loopend:
    ldr r2, =0x023DFC50
    ldr r3, [r2]
    cmp r3, #0
    beq loopend_go
    push {r0, r1}
    mov r0, #0
    str r0, [r2]
    ldr r0, =0x04000006
    ldrh r0, [r0]
    sub r3, r3, #1
    subs r0, r0, r3
    addlt r0, r0, #256
    addlt r0, r0, #7
    ldr r1, [r2, #4]
    sub r1, r1, #4
    cmp r0, r1
    movlt r0, r1
    cmp r0, #0
    movlt r0, #0
    str r0, [r2, #4]
    pop {r0, r1}
loopend_go:
    ldr pc, =0x0208459C

entry_logic:
    push {r0, r1, r2, r4, r5, r6, r7, r8, r9, r10, r11, lr}
    ldr r3, =0x02188759
    str r3, [sp, #8]
    b logic
entry_draw:
    push {r0, r1, r2, r4, r5, r6, r7, r8, r9, r10, r11, lr}
    ldr r3, =0x02188911
    str r3, [sp, #8]
@ normal draw frame: time it
    bl vcount
    mov r7, r0
    ldmia sp, {r0, r1, r2}
    blx r2
    mov r6, r0
    bl vcount
    sub r0, r0, r7
    cmp r0, #0
    addlt r0, r0, #256
    addlt r0, r0, #7
    ldr r3, =0x023DFC40
    str r0, [r3]
    b out

logic:
    bl snap
    ldmia sp, {r0, r1, r2}
    blx r2
    mov r6, r0
    cmp r6, #0
    bne out
@ time left? elapsed since the VBlank (line 192) + last draw + tail after the field + 8 lines margin
@ must fit in 263
    bl vcount
    subs r0, r0, #192
    addlt r0, r0, #256
    addlt r0, r0, #7
    ldr r3, =0x023DFC40
    ldr r3, [r3]
    add r0, r0, r3
    ldr r3, =0x023DFC54
    ldr r3, [r3]
    add r0, r0, r3
    add r0, r0, #8
    sub r0, r0, #256
    cmp r0, #7
    bge out
    ldr r1, [sp, #4]
    bl mid
@ the per-frame updater at fieldmap+0x28 (tasks, effect anims) already ran in this frame's logic
@ step: hide it from the extra draw, or it runs 3 times per 2 frames
    ldr r1, [sp, #4]
    ldr r0, [r1, #0x28]
    ldr r3, =0x023DFC44
    str r0, [r3]
    mov r0, #0
    str r0, [r1, #0x28]
@ that updater also loaded the camera into the 3D engine: load the interpolated camera instead
@ (GFL camera switching 0x02048AD0, r0 = G3D camera)
    ldr r0, [r1, #0xA4]
    cmp r0, #0
    ldrne r3, =0x02048AD0
    blxne r3
@ the draw ends by clearing byte +0x1C8 of [arg0+0x1C]: the frame counter that lets game events
@ (scripts, warps, fades) run only every other frame. Keep it, or events run at 60.
    ldr r0, [sp]
    ldr r0, [r0, #0x1C]
    ldr r3, =0x023DFC48
    str r0, [r3]
    ldrb r2, [r0, #0x1C8]
    str r2, [r3, #4]
    ldmia sp, {r0, r1}
    ldr r3, =0x02188911
    blx r3
    ldr r3, =0x023DFC48
    ldr r0, [r3]
    ldr r2, [r3, #4]
    strb r2, [r0, #0x1C8]
    ldr r1, [sp, #4]
    ldr r3, =0x023DFC44
    ldr r0, [r3]
    str r0, [r1, #0x28]
    bl restore
out:
    bl vcount
    add r0, r0, #1
    ldr r3, =0x023DFC50
    str r0, [r3]
    mov r0, r6
    add sp, sp, #12
    pop {r4, r5, r6, r7, r8, r9, r10, r11, pc}

vcount:
    ldr r0, =0x04000006
    ldrh r0, [r0]
    bx lr

@ r1 = fieldmap. Sets r8 = first map object, r7 = count (max 64), or r7 = 0.
objs:
    mov r7, #0
    ldr r5, [r1, #0x38]
    cmp r5, #0
    bxeq lr
    ldrh r7, [r5, #4]
    cmp r7, #64
    movgt r7, #64
    ldr r8, [r5, #0x18]
    cmp r8, #0
    moveq r7, #0
    bx lr

@ PREV <- positions before the logic step
snap:
    push {lr}
    bl objs
    ldr r9, =0x023DF400
snap_l:
    subs r7, r7, #1
    bmi snap_cam
    ldr r0, [r8, #0x44]
    ldr r2, [r8, #0x48]
    ldr r3, [r8, #0x4C]
    ldr r4, [r8]
    and r4, r4, #1
    stmia r9!, {r0, r2, r3, r4}
    add r8, r8, #0x100
    b snap_l
snap_cam:
    ldr r5, [r1, #0xA4]
    ldr r9, =0x023DFC00
    cmp r5, #0
    streq r5, [r9, #0x30]
    popeq {pc}
    add r0, r5, #0x20
    ldmia r0, {r2, r3, r4}
    stmia r9!, {r2, r3, r4}
    add r0, r5, #0x38
    ldmia r0, {r2, r3, r4}
    stmia r9!, {r2, r3, r4}
    pop {pc}

@ r0 = address of 3 words (current), r9 = 3 prev words, r10 = 3-word save area.
@ Saves current to r10. Writes the midpoint if every axis moved less than 2 tiles.
@ Returns r0 = 1 if written, else 0.
mid3:
    push {r4, r5, r11, lr}
    ldmia r0, {r2, r3, r4}
    stmia r10, {r2, r3, r4}
    mov r11, #0
mid3_l:
    ldr r2, [r10, r11, lsl #2]
    ldr r3, [r9, r11, lsl #2]
    subs r4, r2, r3
    rsbmi r4, r4, #0
    cmp r4, #0x20000
    movge r0, #0
    popge {r4, r5, r11, pc}
    add r11, r11, #1
    cmp r11, #3
    blt mid3_l
    mov r11, #0
mid3_w:
    ldr r2, [r10, r11, lsl #2]
    ldr r3, [r9, r11, lsl #2]
    add r2, r2, r3
    mov r2, r2, asr #1
    str r2, [r0, r11, lsl #2]
    add r11, r11, #1
    cmp r11, #3
    blt mid3_w
    mov r0, #1
    pop {r4, r5, r11, pc}

@ write midpoints (map objects in use before and after, camera eye and target)
mid:
    push {lr}
    bl objs
    ldr r9, =0x023DF400
    ldr r10, =0x023DF800
mid_l:
    subs r7, r7, #1
    bmi mid_cam
    mov r0, #0
    str r0, [r10, #12]
    ldr r2, [r8]
    tst r2, #1
    beq mid_n
    ldr r2, [r9, #12]
    cmp r2, #0
    beq mid_n
    add r0, r8, #0x44
    bl mid3
    str r0, [r10, #12]
mid_n:
    add r8, r8, #0x100
    add r9, r9, #16
    add r10, r10, #16
    b mid_l
mid_cam:
    ldr r5, [r1, #0xA4]
    ldr r9, =0x023DFC00
    ldr r10, =0x023DFC18
    mov r0, #0
    str r0, [r9, #0x30]
    cmp r5, #0
    popeq {pc}
    add r0, r5, #0x20
    bl mid3
    mov r4, r0
    add r9, r9, #12
    add r10, r10, #12
    add r0, r5, #0x38
    bl mid3
    ands r0, r0, r4
    ldr r9, =0x023DFC00
    str r0, [r9, #0x30]
    beq mid_cam_undo
    pop {pc}
@ eye and target must move together: undo a single written one
mid_cam_undo:
    cmp r4, #0
    ldrne r0, =0x023DFC18
    addne r2, r5, #0x20
    beq mid_cam_u2
    ldmia r0, {r3, r4, r11}
    stmia r2, {r3, r4, r11}
mid_cam_u2:
    ldr r0, =0x023DFC24
    add r2, r5, #0x38
    ldmia r0, {r3, r4, r11}
    stmia r2, {r3, r4, r11}
    pop {pc}

@ put the current values back
restore:
    push {lr}
    bl objs
    ldr r10, =0x023DF800
rs_l:
    subs r7, r7, #1
    bmi rs_cam
    ldr r0, [r10, #12]
    cmp r0, #0
    ldmne r10, {r0, r2, r3}
    strne r0, [r8, #0x44]
    strne r2, [r8, #0x48]
    strne r3, [r8, #0x4C]
    add r8, r8, #0x100
    add r10, r10, #16
    b rs_l
rs_cam:
    ldr r5, [r1, #0xA4]
    ldr r9, =0x023DFC00
    ldr r0, [r9, #0x30]
    cmp r0, #0
    cmpne r5, #0
    popeq {pc}
    add r0, r9, #0x18
    ldmia r0, {r2, r3, r4}
    add r0, r5, #0x20
    stmia r0, {r2, r3, r4}
    add r0, r9, #0x24
    ldmia r0, {r2, r3, r4}
    add r0, r5, #0x38
    stmia r0, {r2, r3, r4}
    pop {pc}
    .ltorg
