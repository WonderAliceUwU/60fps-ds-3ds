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
@ this frame, 0 = none), TAIL 0x023DFC54 (estimated lines from the dispatcher's return to the VBlank wait),
@ LOGN 0x023DFC58 (entries in ACT), LOGON 0x023DFC5C (1 while the logic step runs), PRO 0x023DFC60
@ (fieldmap whose frame prologue the logic step deferred, 0 = none), ANIM 0x023DFC68 (map anim system,
@ its saved +0x1C), ACT 0x023DE000-0x023DE7FF (64 x 32: render item position pointer, old xyz, saved
@ current xyz, written flag).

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
    bl prologue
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
    bl patch
    ldr r1, [sp, #4]
    bl snap
    ldr r3, =0x023DFC58
    mov r0, #0
    str r0, [r3]
    str r0, [r3, #8]
    mov r0, #1
    str r0, [r3, #4]
    ldmia sp, {r0, r1, r2}
    blx r2
    mov r6, r0
    ldr r3, =0x023DFC5C
    mov r0, #0
    str r0, [r3]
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
    bl mid_act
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
@ map animations (water, flowers...) advance in every draw (ov021 0x0218CC34, skipped while
@ [[fieldmap+0x48]+0x1C] is 0): hide them from the extra draw, or they run at double speed
    ldr r1, [sp, #4]
    ldr r0, [r1, #0x48]
    cmp r0, #0
    ldrne r2, [r0, #0x1C]
    movne r3, #0
    strne r3, [r0, #0x1C]
    ldr r3, =0x023DFC68
    stmia r3, {r0, r2}
@ the frame's first part (edge map blocks, map anims) is drawn at the end of the logic step: it was
@ deferred (pro_hook), draw it now with the interpolated camera
    bl prologue
@ hiding fieldmap+0x28 also hid its draw-only part (ov021 0x0219047C, called at the start of the 3D
@ draw 0x02189810: talk balloon tail and other immediate polygons): call it here
    ldr r3, =0x023DFC44
    ldr r0, [r3]
    cmp r0, #0
    ldrne r3, =0x0219047D
    blxne r3
    ldmia sp, {r0, r1}
    ldr r3, =0x02188911
    blx r3
    ldr r3, =0x023DFC68
    ldmia r3, {r0, r2}
    cmp r0, #0
    strne r2, [r0, #0x1C]
    ldr r3, =0x023DFC48
    ldr r0, [r3]
    ldr r2, [r3, #4]
    strb r2, [r0, #0x1C8]
    ldr r1, [sp, #4]
    ldr r3, =0x023DFC44
    ldr r0, [r3]
    str r0, [r1, #0x28]
    bl restore
    bl rs_act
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

@ ---- render item positions (billboard actors: player and NPC sprites) ----
@ The logic step copies each map object's position into a render item with the setter 0x0204F638
@ (r0 container, r1 index, r2 -> xyz, item = [r0+8] + index*0x1C, xyz at +4). The draw places the
@ sprites from those items, not from the map objects, so they must be interpolated too (otherwise
@ every sprite is half a step ahead in the extra draw: 1 px flicker, a ghost image).
@ set_hook replaces the setter's first instruction (b set_hook, same length). While LOGON is set it
@ logs each item's position before its first change in this logic step.
set_hook:
    ldr r3, [r0, #8]
    mov r12, #0x1C
    mla r3, r1, r12, r3
    add r3, r3, #4
    ldr r12, =0x023DFC5C
    ldr r12, [r12]
    cmp r12, #0
    beq set_copy
    push {r4, r5, r6, r7}
    ldr r4, =0x023DFC58
    ldr r5, [r4]
    ldr r6, =0x023DE000
    mov r7, #0
set_find:
    cmp r7, r5
    bge set_add
    ldr r12, [r6, r7, lsl #5]
    cmp r12, r3
    beq set_done
    add r7, r7, #1
    b set_find
set_add:
    cmp r5, #64
    bge set_done
    add r12, r6, r5, lsl #5
    str r3, [r12]
    ldmia r3, {r0, r1, r7}
    stmib r12, {r0, r1, r7}
    add r5, r5, #1
    str r5, [r4]
set_done:
    pop {r4, r5, r6, r7}
set_copy:
    ldmia r2, {r0, r1, r2}
    stmia r3, {r0, r1, r2}
    bx lr

@ write the midpoint of every logged item (old -> current), saving the current values
mid_act:
    push {r7, r8, r9, r10, lr}
    ldr r7, =0x023DFC58
    ldr r7, [r7]
    ldr r8, =0x023DE000
ma_l:
    subs r7, r7, #1
    bmi ma_end
    ldr r0, [r8]
    add r9, r8, #4
    add r10, r8, #16
    bl mid3
    str r0, [r8, #28]
    add r8, r8, #32
    b ma_l
ma_end:
    pop {r7, r8, r9, r10, pc}

@ put the current values back
rs_act:
    ldr r12, =0x023DFC58
    ldr r12, [r12]
    ldr r1, =0x023DE000
ra_l:
    subs r12, r12, #1
    bxmi lr
    ldr r0, [r1, #28]
    cmp r0, #0
    ldrne r0, [r1]
    addne r2, r1, #16
    ldmne r2, {r2, r3}
    strne r2, [r0]
    strne r3, [r0, #4]
    ldrne r2, [r1, #24]
    strne r2, [r0, #8]
    add r1, r1, #32
    b ra_l

@ ---- arm9 code patches, applied here (only in the field, so arm9 is fully decompressed) and only
@ while the word is still the original. Each write cleans the D-cache line and invalidates the
@ I-cache line (melonDS / hardware ARM9 caches): Platinum lesson 6.
@ 0x020051A0 Thumb "blx OS_WaitIrq" (E9FCF07F) -> "blx loopend"
@ 0x0204F638 ARM "ldr r3, [r0, #8]" (E5903008) -> "b set_hook"
patch:
    push {r4, lr}
@ NNS anim format table: joint-animation calc (0x0206EB7C) -> anim.s jnt_wrap (data word, no cache op)
    ldr r0, =0x020A8224
    ldr r1, [r0]
    ldr r2, =0x0206EB7C
    cmp r1, r2
    ldreq r1, =0x023DE800
    streq r1, [r0]
@ cutscene track getters (Thumb, 4-aligned) -> anim.s trk entries: "bx pc, nop, ldr pc,[pc,#-4], .word"
    ldr r4, =0x02011610
    ldr r1, =0x6A811C0A
    ldr r2, =0x023DE804
    bl thpatch
    ldr r4, =0x02011638
    ldr r1, =0x6AC11C0A
    ldr r2, =0x023DE808
    bl thpatch
    ldr r4, =0x02011660
    ldr r1, =0x6B011C0A
    ldr r2, =0x023DE80C
    bl thpatch
    ldr r4, =0x020051A0
    ldr r0, [r4]
    ldr r1, =0xE9FCF07F
    cmp r0, r1
    bne patch2
    ldr r0, =loopend
    sub r0, r0, r4
    sub r0, r0, #4
    mov r1, r0, lsr #12
    ldr r2, =0x7FF
    and r1, r1, r2
    orr r1, r1, #0xF000
    mov r0, r0, lsr #1
    and r0, r0, r2
    orr r0, r0, #0xE800
    orr r1, r1, r0, lsl #16
    str r1, [r4]
    bl flush
patch2:
    ldr r4, =0x0204F638
    ldr r0, [r4]
    ldr r1, =0xE5903008
    cmp r0, r1
    popne {r4, pc}
    ldr r0, =set_hook
    sub r0, r0, r4
    sub r0, r0, #8
    mov r0, r0, asr #2
    bic r0, r0, #0xFF000000
    orr r0, r0, #0xEA000000
    str r0, [r4]
    bl flush
    pop {r4, pc}

@ r4 = Thumb function (4-aligned), r1 = its original first word, r2 = ARM target. Only while original.
thpatch:
    ldr r0, [r4]
    cmp r0, r1
    bxne lr
    push {lr}
    ldr r0, =0x46C04778
    ldr r1, =0xE51FF004
    stmia r4, {r0, r1, r2}
    bl flush
    add r4, r4, #8
    bl flush
    pop {pc}

@ r4 = patched address: clean D line, drain write buffer, invalidate I line
flush:
    mov r0, #0
    mcr p15, 0, r4, c7, c10, 1
    mcr p15, 0, r0, c7, c10, 4
    mcr p15, 0, r4, c7, c5, 1
    bx lr

@ ---- frame prologue ----
@ The logic step ends (ov021 0x021888C8 -> 0x02189084) by starting the 3D frame: camera load, edge map
@ blocks, map animation models (0x021897DC, through the table at ov021 0x021D35D8 indexed by
@ fieldmap+0x12C). The draw on the next frame adds the rest and swaps. With two draws per logic step the
@ second one lacked that part (clear colour wedge at map edges, whole screen flicker at some spots).
@ The table entry points here: while the logic step runs (LOGON) the prologue is only recorded (PRO =
@ fieldmap), and prologue runs it before each draw. Otherwise it goes straight to the original.
pro_hook:
    mov r12, r0
    ldr r12, =0x023DFC5C
    ldr r12, [r12]
    cmp r12, #0
    ldreq r12, =0x021897DD
    bxeq r12
    ldr r12, =0x023DFC60
    str r0, [r12]
    bx lr

@ run the deferred prologue (0x02189084, fieldmap) with ARM9 main-memory priority, as 0x021888C8 does
prologue:
    push {r4, lr}
    ldr r3, =0x023DFC60
    ldr r0, [r3]
    cmp r0, #0
    popeq {r4, pc}
    ldr r4, =0x04000204
    ldrh r1, [r4]
    bic r1, r1, #0x8000
    strh r1, [r4]
    ldr r3, =0x02189085
    blx r3
    ldrh r1, [r4]
    orr r1, r1, #0x8000
    strh r1, [r4]
    pop {r4, pc}
    .ltorg
