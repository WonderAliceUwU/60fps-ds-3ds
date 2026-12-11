@ Pokemon SoulSilver (US), optional extra "Battles at 60" (the battle at 60 fps at the original speed).
@ Assemble:  tools/asm.py asm 023DF400 -f games/soulsilver/caves/battle.s
@ The gate's battle part (battlegate.s) sets BCAND (0x023DF0F9), the input hook BFLAG (0x023DF0FA) = 1 for a battle step at 60, together
@ with FLAG (0x023DF0F0, which halves the anim clocks), and counts steps in STEP (0x023DF0FB).
@ Idea: everything in a battle that advances per step runs "at 30": only on even steps, with FLAG
@ cleared (so anim clocks it calls are not halved twice). That keeps every timer, move animation,
@ text, gauge, fade and sound at its original speed with no per-function rescale. What still runs every
@ step (60 Hz picture): drawing (SysTask_DrawSprites), cell anims (halved by FLAG) and the tasks in
@ the WHITE list, which must be rescaled for 60 themselves.
@ Pressed keys / touches of a skipped step are carried to the next even step, so no input is lost.

@ 0x023DF400 variables (not written by the codes: the cheat engine would reset them every frame)
saved:   .word 0, 0, 0, 0, 0        @ pressedKeysRaw, pressedKeysRepeatableRaw, pressedKeys, pressedKeysRepeatable, touchPressed
snap:    .word 0                    @ BFLAG, STEP copied at the start of the step (0x023DF414, 415), IN30 (416):
         .word 0, 0                 @ the gate changes them mid-step, before the 2nd text printer run, fades, sound

@ 0x023DF420 fixed entry points (420-454) (the patched sites jump here, so the code below can change freely)
    b     task                  @ 420 SysTaskManager_ExecuteTasks callback call
    b     bmain                 @ 424 ApplicationMain_Battle
    b     fade                  @ 428 ExecScreenFade
    b     sound                 @ 42C SoundSystem_Tick
    b     particle              @ 430 ParticleSystem_Update
    b     montick               @ 434 Pokemon sprite anim tick
    b     input                 @ 438 ReadKeypadAndTouchpad
    b     pdraw                 @ 43C SPLManager_Draw (particles drawn half a step ahead)
    b     msprite               @ 440 PokemonSpriteManager_DrawSprites (entry hook)
    b     sdraw                 @ 444 SpriteSystem_DrawSprites (entry hook)
    b     sfree                 @ 448 SpriteSystem_FreeSpriteManager (entry hook)
    b     bright                @ 44C BrightnessController_Update
    b     pal                   @ 450 Pokemon sprite palettes and color fades
    b     ftask                 @ 454 field task runner (scripts, events)

@ call30: r12 = function (Thumb, +1), r0-r3 its arguments. Skipped on odd steps while BFLAG
@ (returns r0 = 0), otherwise run with FLAG cleared. Without BFLAG a plain call.
call30:
    stmfd sp!, {r4, r5, r6, r7, r8, lr}
    adr   r4, snap
    ldrb  r5, [r4]              @ BFLAG of this step
    cmp   r5, #0
    beq   1f
    ldrb  r5, [r4, #1]          @ STEP of this step
    tst   r5, #1
    movne r0, #0
    ldmnefd sp!, {r4, r5, r6, r7, r8, pc}
    ldrb  r7, [r4, #2]          @ IN30 (sprite draws inside are recorded for odd steps)
    mov   r6, #1
    strb  r6, [r4, #2]
    ldr   r8, litFlags
    ldrb  r5, [r8]              @ FLAG
    mov   r6, #0
    strb  r6, [r8]
    blx   r12
    strb  r5, [r8]
    strb  r7, [r4, #2]
    ldmfd sp!, {r4, r5, r6, r7, r8, pc}
1:  blx   r12
    ldmfd sp!, {r4, r5, r6, r7, r8, pc}

@ SysTaskManager_ExecuteTasks 0x0201F880, site 0x0201F8A8 (was ldr r1,[r0,#0x10] + blx r2):
@ r0 = task, r2 = callback, r5 = manager. VBlank-IRQ tasks (real time) and WHITE run as they are.
task:
    ldr   r1, [r0, #0x10]       @ param
    mov   r12, r2
    adr   r3, snap
    ldrb  r3, [r3]              @ BFLAG of this step
    cmp   r3, #0
    bxeq  r12                   @ not a battle step at 60: as the original (returns to 0x0201F8AC)
    ldr   r3, litSys
    ldr   r3, [r3, #0x1C]       @ gSystem.vBlankTaskMgr
    cmp   r3, r5
    bxeq  r12
    ldr   r3, litWhite
    adr   r2, snap
    ldrb  r2, [r2]
    cmp   r2, #2                @ event or free step: the field's own tasks run every step
    ldrge r3, litWhiteEv
2:  ldr   r2, [r3], #4
    cmp   r2, #0
    beq   call30
    cmp   r2, r12
    bxeq  r12
    b     2b

@ Battle application main: ApplicationMain_Battle 0x0203E3AC, site 0x0203E3AE (was bl Battle_Main)
bmain:
    ldr   r12, litBattleMain
    b     call30
@ Field main 0x0203E0CC: field task runner 0x02050544 (script VM, events, warps), site 0x0203E0D6.
@ Skipped (r0 = 0, "task not finished") on odd event steps. Free steps (BFLAG 3) run it as it is
@ (a task the player starts runs in the same step, as in the original).
ftask:
    ldr   r12, litFTask
    adr   r1, snap
    ldrb  r1, [r1]
    cmp   r1, #3
    bxeq  r12
    b     call30
@ Main loop: BrightnessController_Update (site 0x02000E2A), ExecScreenFade (0x02000E2E), SoundSystem_Tick
@ (0x02000E3C): brightness, screen fades and sound fades once per original step.
bright:
    ldr   r12, litBright
    b     call30
fade:
    ldr   r12, litFade
    b     call30
sound:
    ldr   r12, litSound
    b     call30
@ ParticleSystem_UpdateAll 0x02015460: ParticleSystem_Update (SPL calc) per system, site 0x0201546E.
particle:
    ldr   r12, litPart
    b     call30
@ PokemonSpriteManager_DrawSprites 0x02008120: per-sprite anim tick, site 0x020081B4 (bl 0x0200925C).
montick:
    ldr   r12, litTick
    b     call30
@ PokemonSpriteManager_DrawSprites: per-manager palette update 0x0200994C (sprite color fades: +0x48 value,
@ +0x49 target, +0x4A counter, +0x4B delay, started by 0x020090B4), site 0x0200812C. Move anims wait for
@ the fade (Eruption ended 12 steps early without this).
pal:
    ldr   r12, litPal
    b     call30

@ Main loop: ReadKeypadAndTouchpad (site 0x02000DB4). On a battle step at 60: odd steps (whose
@ per-step logic is skipped) save the new presses, the next even step adds them.
input:
    stmfd sp!, {r4, r5, r6, lr}
    ldr   r12, litRead
    blx   r12
    ldr   r0, litFlags
    ldr   r1, litSys
    adr   r2, saved
    ldrb  r3, [r0]              @ FLAG of the gate just run (after the CPU load fallback)
    cmp   r3, #0
    ldrneb r3, [r0, #9]         @ BCAND (battlegate.s)
    strb  r3, [r0, #0xA]        @ BFLAG (0x023DF0FA): 1 = battle step at 60, 2 = event step at 60
    ldrh  r3, [r0, #0xA]        @ BFLAG, STEP
    and   r12, r3, #0xFF        @ odd battle/event step (BFLAG 1, 2) with a new press (keys or touch):
    sub   r12, r12, #1          @ take it now, this step becomes even. Waiting for the next even step
    cmp   r12, #1               @ made menus answer a step late (see GAME.md lesson 15)
    bhi   5f
    tst   r3, #0x100
    beq   5f
    ldr   r12, [r1, #0x48]      @ pressedKeys
    ldrh  r6, [r1, #0x64]       @ touchPressed
    orrs  r12, r12, r6
    addne r3, r3, #0x100
    movne r12, r3, lsr #8
    strneb r12, [r0, #0xB]      @ STEP
5:
    ldrb  r12, [r2, #0x14]      @ BFLAG of the previous step
    strh  r3, [r2, #0x14]       @ snapshot for this step
    orr   r12, r12, r3
    tst   r12, #0xFF
    ldmeqfd sp!, {r4, r5, r6, pc} @ 2nd step out of battle: saved presses and RLIST are clear already
                                @ (keeps the overworld cost of the extra low)
    bl    rlistop
    mov   r4, #0
1:  adr   r5, koffs
    ldrb  r5, [r5, r4]
    add   r5, r1, r5            @ gSystem field
    ldr   r6, [r2, r4, lsl #2]  @ saved presses
    mvn   r12, #0
    cmp   r4, #4
    moveq r12, r12, lsr #16     @ touchPressed is a halfword (touchHeld above it)
    and   r0, r3, #0xFF
    cmp   r0, #3
    cmpne r0, #0
    beq   3f                    @ not a battle or event step at 60 (free steps read keys every step): drop
    tst   r3, #0x100
    beq   2f
    ldr   r0, [r5]              @ odd step: save
    and   r0, r0, r12
    orr   r6, r6, r0
    str   r6, [r2, r4, lsl #2]
    b     4f
2:  ldr   r0, [r5]              @ even step: add the saved presses
    orr   r0, r0, r6
    str   r0, [r5]
3:  mov   r6, #0
    str   r6, [r2, r4, lsl #2]
4:  add   r4, r4, #1
    cmp   r4, #5
    blt   1b
    ldmfd sp!, {r4, r5, r6, pc}
koffs: .byte 0x3C, 0x40, 0x48, 0x4C, 0x64, 0, 0, 0   @ pressedKeysRaw, ..RepeatableRaw, pressedKeys, ..Repeatable, touchPressed

@ ParticleSystem_Draw 0x020153D8: SPLManager_Draw(manager r0, view r1), site 0x020153FC (blx 0x020981D4).
@ Particles move only on even steps (call30), and are drawn before they move: on an even step the
@ picture would repeat the odd step's. So on even steps draw them half a step ahead (position +
@ (particle velocity + emitter velocity) / 2, the motion of the coming update) and put them back.
pdraw:
    stmfd sp!, {r4, r5, r6, r7, r8, r9, r10, lr}
    mov   r4, r0
    mov   r5, r1
    adr   r6, snap
    ldrh  r6, [r6]              @ BFLAG | STEP << 8 of this step
    tst   r6, #0xFF
    beq   7f
    tst   r6, #0x100
    bne   7f                    @ odd step: positions are fresh
    mov   r1, #1
    bl    shift
    mov   r0, r4
    mov   r1, r5
    ldr   r12, litSplDraw
    blx   r12
    mov   r0, r4
    mvn   r1, #0
    bl    shift
    ldmfd sp!, {r4, r5, r6, r7, r8, r9, r10, pc}
7:  ldr   r12, litSplDraw
    blx   r12
    ldmfd sp!, {r4, r5, r6, r7, r8, r9, r10, pc}
@ shift(manager r4, sign r1): every particle of every active emitter, position += sign * (v + ev) / 2
shift:
    ldr   r0, [r4, #4]          @ activeEmitters.first
1:  cmp   r0, #0
    bxeq  lr
    add   r2, r0, #8            @ particles, then childParticles (+0x14)
    mov   r8, #2
2:  ldr   r3, [r2]
3:  cmp   r3, #0
    beq   5f
    mov   r6, #0                @ x, y, z
6:  add   r7, r0, r6
    ldr   r7, [r7, #0x34]       @ emitter velocity
    add   r12, r3, r6
    ldr   r9, [r12, #0x14]      @ particle velocity
    add   r9, r9, r7
    mov   r9, r9, asr #1
    cmp   r1, #0
    rsblt r9, r9, #0
    ldr   r7, [r12, #8]
    add   r7, r7, r9
    str   r7, [r12, #8]
    add   r6, r6, #4
    cmp   r6, #12
    blt   6b
    ldr   r3, [r3]
    b     3b
5:  add   r2, r2, #0xC
    subs  r8, r8, #1
    bne   2b
    ldr   r0, [r0]
    b     1b

@ PokemonSpriteManager_DrawSprites 0x02008120 (Thumb), entry hook at 0x02008120: `ldr r3,[pc,#0]` +
@ `bx r3` + literal 0x023DF440 (replaces push {r3-r7,lr} + sub sp,#0x20 + adds r5,r0,#0 + half of
@ bl 0x020094FC, all redone here, the body continues at 0x0200812A).
@ Battle sprites move only on even steps (tasks run "at 30"), so an even step's picture would show the
@ new position twice. On even steps the 4 sprites are drawn at the midpoint between the previous and
@ the new position/scale (half a step of lag), then the new values are put back.
@ Per sprite (stride 0xAC, transforms at +0x24): xCenter +0x24, yCenter +0x26, scaleX +0x34, scaleY +0x36.
msprite:
    stmfd sp!, {r4, lr}
    mov   r4, r0
    bl    mpre
    mov   r0, r4
    adr   lr, 1f
    stmfd sp!, {r3, r4, r5, r6, r7, lr}
    sub   sp, sp, #0x20
    mov   r5, r0
    ldr   r12, litMs1
    blx   r12                   @ bl 0x020094FC (r0 = manager)
    ldr   r12, litMs2
    bx    r12                   @ rest of DrawSprites, returns to 1:
1:  mov   r0, r4
    bl    mpost
    ldmfd sp!, {r4, pc}
@ mpre(r0 = manager): on a battle step at 60 with an even STEP, midpoint the fields of active sprites
@ whose previous values are valid and close (|delta| <= 32 px / 0x40 scale), keep the new values in MCUR.
mpre:
    stmfd sp!, {r4, r5, r6, r7, r8, r9, r10, lr}
    ldr   r7, litMvars          @ MPREV 4x8 bytes, MCUR +0x20, MVALID +0x40 (4 bytes), MDONE +0x44
    mov   r1, #0
    strb  r1, [r7, #0x44]
    adr   r2, snap
    ldrh  r2, [r2]
    tst   r2, #0xFF
    streq r1, [r7, #0x40]       @ not a battle step at 60: forget the previous positions
    ldmeqfd sp!, {r4, r5, r6, r7, r8, r9, r10, pc}
    tst   r2, #0x100
    ldmnefd sp!, {r4, r5, r6, r7, r8, r9, r10, pc}
    mov   r1, #1
    strb  r1, [r7, #0x44]       @ MDONE: mpost stores the new values as previous
    mov   r4, #0                @ sprite index
2:  add   r5, r7, r4, lsl #3    @ MPREV[i]
    add   r8, r7, #0x40
    ldrb  r9, [r8, r4]          @ previous valid
    ldr   r1, [r0]
    tst   r1, #1                @ and sprite active
    moveq r9, #0
    mov   r6, #0                @ field index
3:  adr   r1, mfld
    ldrb  r2, [r1, r6]
    ldrsh r1, [r0, r2]          @ new value
    add   r10, r5, r6, lsl #1
    strh  r1, [r10, #0x20]      @ MCUR
    cmp   r9, #0
    beq   4f
    ldrsh r12, [r10]            @ previous
    sub   r3, r1, r12
    cmp   r3, #0
    rsblt r3, r3, #0
    cmp   r6, #2
    movlt r8, #32               @ |delta| limit: 32 px, scale 0x40
    movge r8, #0x40
    cmp   r3, r8
    bgt   4f
    add   r1, r1, r12
    mov   r1, r1, asr #1
    strh  r1, [r0, r2]          @ midpoint
4:  add   r6, r6, #1
    cmp   r6, #4
    blt   3b
    add   r0, r0, #0xAC
    add   r4, r4, #1
    cmp   r4, #4
    blt   2b
    ldmfd sp!, {r4, r5, r6, r7, r8, r9, r10, pc}
mfld: .byte 0x24, 0x26, 0x34, 0x36   @ xCenter, yCenter, scaleX, scaleY
@ mpost(r0 = manager): put the new values back and keep them as the previous ones
mpost:
    ldr   r3, litMvars
    ldrb  r1, [r3, #0x44]
    cmp   r1, #0
    bxeq  lr
    mov   r2, #0
1:  add   r12, r3, r2, lsl #3
    ldrh  r1, [r12, #0x20]
    strh  r1, [r0, #0x24]
    strh  r1, [r12]
    ldrh  r1, [r12, #0x22]
    strh  r1, [r0, #0x26]
    strh  r1, [r12, #2]
    ldrh  r1, [r12, #0x24]
    strh  r1, [r0, #0x34]
    strh  r1, [r12, #4]
    ldrh  r1, [r12, #0x26]
    strh  r1, [r0, #0x36]
    strh  r1, [r12, #6]
    ldr   r1, [r0]
    and   r1, r1, #1            @ valid = active
    add   r12, r3, #0x40
    strb  r1, [r12, r2]
    add   r0, r0, #0xAC
    add   r2, r2, #1
    cmp   r2, #4
    blt   1b
    bx    lr

@ Sprite managers drawn by tasks that run only on even steps (most move animations draw their own
@ OAM sprites: stat change, Poke Ball...) would vanish on odd steps (flicker). SpriteSystem_DrawSprites
@ 0x0200D020 is replaced (entry hook, its body is SpriteList_Update([manager])): inside call30 the
@ manager is recorded in RLIST, and at the start of each odd step the recorded managers are drawn
@ again. Draws run with FLAG = 1 on battle steps at 60 (cell anims half a frame per step, so even +
@ odd = the original one frame). SpriteSystem_FreeSpriteManager 0x0200D0D4 removes freed managers.
sdraw:
    stmfd sp!, {r4, r5, r6, lr}
    mov   r4, r0
    ldr   r5, litSnap
    ldrb  r6, [r5]              @ BFLAG of this step
    cmp   r6, #0
    beq   3f
    ldrb  r6, [r5, #2]          @ IN30
    cmp   r6, #0
    beq   1f
    ldr   r1, litRlist
    mov   r2, #0
2:  ldr   r3, [r1, r2, lsl #2]
    cmp   r3, r4
    beq   1f
    cmp   r3, #0
    streq r4, [r1, r2, lsl #2]
    beq   1f
    add   r2, r2, #1
    cmp   r2, #8
    blt   2b
1:  ldr   r5, litFlags
    ldrb  r6, [r5]
    mov   r1, #1
    strb  r1, [r5]
    ldr   r0, [r4]
    ldr   r12, litSLU
    blx   r12
    strb  r6, [r5]
    ldmfd sp!, {r4, r5, r6, pc}
3:  ldr   r0, [r4]
    ldr   r12, litSLU
    blx   r12
    ldmfd sp!, {r4, r5, r6, pc}
@ rlistop(r3 = BFLAG | STEP << 8 of this step), at the start of the step: odd -> draw RLIST again,
@ otherwise clear it. Keeps r0-r3.
rlistop:
    stmfd sp!, {r0, r1, r2, r3, r4, r5, r6, lr}
    ldr   r4, litRlist
    mov   r5, #0
    tst   r3, #0xFF
    beq   3f
    tst   r3, #0x100
    beq   3f
1:  ldr   r0, [r4, r5, lsl #2]
    cmp   r0, #0
    blne  sdraw
    add   r5, r5, #1
    cmp   r5, #8
    blt   1b
    ldmfd sp!, {r0, r1, r2, r3, r4, r5, r6, pc}
3:  mov   r0, #0
4:  str   r0, [r4, r5, lsl #2]
    add   r5, r5, #1
    cmp   r5, #8
    blt   4b
    ldmfd sp!, {r0, r1, r2, r3, r4, r5, r6, pc}
@ SpriteSystem_FreeSpriteManager(system r0, manager r1) 0x0200D0D4 (entry hook): drop it from RLIST,
@ then the original body (system->count--, Heap_Free(manager)).
sfree:
    ldr   r3, litRlist
    mov   r12, #0
1:  ldr   r2, [r3, r12, lsl #2]
    cmp   r2, r1
    moveq r2, #0
    streq r2, [r3, r12, lsl #2]
    add   r12, r12, #1
    cmp   r12, #8
    blt   1b
    ldr   r2, [r0, #4]
    sub   r2, r2, #1
    str   r2, [r0, #4]
    mov   r0, r1
    ldr   r3, litHeapFree
    bx    r3

litFlags:      .word 0x023DF0F0
litSnap:       .word snap
litSys:        .word 0x021D110C
litBattleMain: .word 0x022378C1    @ Battle_Main (ov12)
litFade:       .word 0x0200FB2D
litBright:     .word 0x0200B595
litSound:      .word 0x02004209
litRead:       .word 0x0201A4DD
litPart:       .word 0x02015415
litTick:       .word 0x0200925D
litPal:        .word 0x0200994D
litSplDraw:    .word 0x020981D4
litMs1:        .word 0x020094FD
litMs2:        .word 0x0200812B
litWhite:      .word white
litWhiteEv:    .word whiteev
litFTask:      .word 0x02050545    @ field task runner
litRlist:      .word 0x023DFB60    @ RLIST: 8 sprite managers (not written by the codes)
litSLU:        .word 0x0202457D    @ SpriteList_Update
litHeapFree:   .word 0x0201AB0D
litMvars:      .word 0x023DFB00    @ sprite interpolation variables (not written by the codes)
@ Event steps: the tasks of the free overworld (they already run at 60 there, rescaled by FLAG), found
@ by notes/task_census.py in states 1, 3, 4, 6. Event tasks (text printers, movement scripts, door and
@ fade tasks, camera) are throttled.
whiteev:
    .word 0x0205F12D            @ map objects
    .word 0x02068BFD
    .word 0x021EB56D            @ (ov1 field tasks)
    .word 0x021F69C1
    .word 0x021FA565
    .word 0x021FA7F9
    .word 0x021FD4F5
    .word 0x0225A321
    .word 0x021FA71D            @ (gSystem +0x20 manager)
@ Tasks that run every step (drawing, and tasks rescaled for 60). Callback addresses (Thumb +1), 0 ends.
white:
    .word 0x02239811            @ SysTask_DrawSprites (ov12): draws every step
    .word 0x00000000            @ end (more entries can follow: nothing is after this list)
