@ Spider-Man Friend or Foe, 60 fps core (ARM caves).
@ Assemble and build codes.txt:  .venv/bin/python games/fof/notes/build_codes.py
@ BASE must match BASE in build_codes.py (0x0237FC00: 1 KB below the ARM7 image at 0x02380000, zero
@ and never written in menus or gameplay, see GAME.md "Code caves").
    .equ BASE, 0x0237F800
@ The engine is a time-based task scheduler (0x020935A4): each task has a period in microseconds at
@ task+0x18 (gameplay tasks 50000 = 20 Hz). Logic is fixed-step: everything moves a fixed amount per run.
@ Entry points (fixed offsets from BASE, keep the .org lines). Sites: see build_codes.py.
@   +0x00 PA  site 0x020936F4 (ARM) "bl"  was `ldr r1,[r2,#0x18]`   period for the timer slot
@   +0x18 PB  site 0x020937D4 (ARM) "bl"  was `ldr r0,[r5,#0x18]`   period for the early-run test
@   +0x40 IP  site 0x02014296 (Thumb) "blx" was `bl 0x02013CCC`     integrator: pos += vel/3
@   +0x80 IK  site 0x0201422E (Thumb) "blx" was `ldr r0,[pc,#0x9c]` + `ldr r0,[r7,r0]`  impulse decay dk/3
PA: ldr   r1, [r2, #0x18]
    push  {r0, lr}
    mov   r0, r2
    bl    MAP
    pop   {r0, lr}
    bx    lr
    .org 0x18
PB: ldr   r0, [r5, #0x18]
    push  {r1, lr}
    mov   r1, r0
    mov   r0, r5
    bl    MAP
    mov   r0, r1
    pop   {r1, lr}
    bx    lr
    .org 0x40
@ r0 = pos (obj+0x2C), r1 = per-step displacement (obj+0xFC). pos[i] += vel[i] / 3 (v * 0x5556 >> 16).
IP: push  {r4, r5, lr}
    ldr   r12, L3
    ldr   r12, [r12]
    mov   r4, #3
1:  ldr   r2, [r1], #4
    smull r3, r5, r2, r12
    mov   r3, r3, lsr #16
    orr   r3, r3, r5, lsl #16
    ldr   r2, [r0]
    add   r2, r2, r3
    str   r2, [r0], #4
    subs  r4, r4, #1
    bne   1b
    pop   {r4, r5, pc}
L3: .word BASE + 0x2F4                @ F = dt * 0x5556 (dt/3 in 1/65536)
    .org 0x80
@ r7 = obj. Return r0 = [obj+0x130] / 3 (decay of the impulse magnitude [obj+0x12C]) (r1, r2 kept).
IK: ldr   r0, [r7, #0x130]
    ldr   r12, L3
    ldr   r12, [r12]
    smull r3, r12, r0, r12
    mov   r0, r3, lsr #16
    orr   r0, r0, r12, lsl #16
    bx    lr
    .org 0xA0
@ JG: jump/fall gravity. Sites 0x02034B50 (FUN_02034B3C) and 0x02034BE0 (FUN_02034BCC), Thumb "blx",
@ were `ldr r0,[r0]` + `rsbs r1,r0,#0` (g = per-step vertical speed loss from a vfunc).
@ Returns r1 = -(g / 3).
JG: ldr   r0, [r0]
    ldr   r12, L3
    smull r3, r12, r0, r12
    mov   r1, r3, lsr #16
    orr   r1, r1, r12, lsl #16
    rsb   r1, r1, #0
    bx    lr
    .org 0xC0
@ JH: jump rise hold (FUN_02038504): counter c (+1 per step) holds the takeoff speed while
@ c*0x1000 < D (D-1 steps). At 60: c*0x1000 < 3D - 3*0x1000 (3D-4 steps, measured peak -1.5 %, +2 was +7 %).
@ Site 0x02038564 Thumb "blx", was `lsls r0,r0,#0xc` + `cmp r1,r0` (flags survive bx lr).
JH: add   r0, r0, #3
    mov   r0, r0, lsl #12
    add   r1, r1, r1, lsl #1
    cmp   r1, r0
    bx    lr
    .org 0xE0
@ AS: animation speed. Animation player 0x020714F8 (anim task 0x02070FA8, per object per step):
@ frame [[p+0x10]] (fx32) += or -= speed [p+0x18], events fire when the frame crosses an event frame.
@ Sites 0x02071520 and 0x02071544 (ARM "bl"), were `ldr r0,[r8,#0x18]`. Returns r0 = speed * dt/3.
AS: ldr   r0, [r8, #0x18]
    push  {r3}
    ldr   r3, LF2
    ldr   r3, [r3]
    smull r3, r12, r0, r3
    mov   r0, r3, lsr #16
    orr   r0, r0, r12, lsl #16
    pop   {r3}
    bx    lr
LF2: .word BASE + 0x2F4
    .org 0x108
@ DTC: end of TK (r1 = VBlank counter). dt = VBlanks since the previous step, 1..3, F = dt * 0x5556:
@ physics and animation scale by dt/3, so a slow scene (DS cannot reach 60) keeps the game speed.
DTC: ldr  r2, LPREV
    ldr   r3, [r2]
    str   r1, [r2]
    sub   r3, r1, r3
    cmp   r3, #1
    movlt r3, #1
    cmp   r3, #3
    movgt r3, #3
    mov   r12, #0x5500
    orr   r12, r12, #0x56
    mul   r1, r3, r12
    str   r1, [r2, #4]
    bx    lr
LPREV: .word BASE + 0x2F0
    .org 0x140
@ FG: logic view of the animation frame. Getter 0x020150A8(out, actor) stores [[anim+0x10]] (anim =
@ [actor+0xDC], 0xFFFFF000 if [actor+0xD8] or anim is null). 58 callers, many test `frame == X`
@ (attack hit frames, sounds). At 60 the frame moves by speed/3, so exact values were skipped and
@ punches never hit. Store the frame rounded to the nearest point of the original grid (multiples of
@ s = original per-step speed [anim+0x18]). Actor logic runs at 20 Hz (RG), so it sees the same
@ sequence of frames as the original.
@ Reverse playback, s <= 0 or f < 0: f as is.
@ Site: the getter is a leaf (lr not saved), so it is replaced by a plain jump: 0x020150A8 Thumb
@ `ldr r2,[pc,#0]` + `bx r2` + .word BASE+0x140 at 0x020150AC. The cave does the whole getter.
FG: ldr   r2, [r1, #0xd8]
    cmp   r2, #0
    ldrne r1, [r1, #0xdc]
    cmpne r1, #0
    ldreq r2, LNONE
    streq r2, [r0]
    bxeq  lr
    ldr   r2, [r1, #0x10]
    ldr   r2, [r2]
    ldr   r3, [r1, #0x18]
    ldrb  r12, [r1, #0x20]
    tst   r12, #1
    bne   9f
    cmp   r3, #0
    ble   9f
    cmp   r2, #0
    blt   9f
    push  {r4}
    mov   r12, r3
    mov   r4, r2
1:  cmp   r12, r4, lsr #1
    movls r12, r12, lsl #1
    bls   1b
2:  cmp   r4, r12
    subhs r4, r4, r12
    cmp   r12, r3
    movhi r12, r12, lsr #1
    bhi   2b
    sub   r1, r2, r4
    cmp   r4, r3, lsr #1
    addhs r1, r1, r3
    pop   {r4}
    str   r1, [r0]
    bx    lr
9:  str   r2, [r0]
    bx    lr
LNONE: .word 0xFFFFF000
    .org 0x200
@ TK: (unused since TKM, kept for reference) 20 Hz logic tick. Actor manager task update 0x020C313C (once per step): sets TICK = 1 when
@ VBlank counter / 3 changed since the last tick, else 0. Site 0x020C3140 ARM "bl", was
@ `ldr r4,[r0,#0x2c]` (lr already saved). Keeps r0.
TK: ldr   r1, LVB
    ldr   r1, [r1]
    ldr   r2, L13t
    smull r3, r12, r1, r2
    ldr   r2, LTLAST
    ldr   r3, [r2]
    cmp   r3, r12
    strne r12, [r2]
    movne r3, #1
    moveq r3, #0
    str   r3, [r2, #4]
    ldr   r4, [r0, #0x2c]
    b     DTC
LVB:  .word 0x0210E1D8
L13t: .word 0x55555556
LTLAST: .word BASE + 0x2F8
    .org 0x240
@ RG: actor state-machine runner 0x02014D74 (AI, input, state timers, all fixed 20 Hz logic) runs
@ only on logic ticks. Site 0x02014D76 Thumb "blx", was `sub sp,#4` + `adds r5,r0,#0` (after
@ `push {r4-r7,lr}`). Off-tick: jump to 0x02014E6C (Thumb), skipping vfuncs +0x8C/+0x64 and the
@ state loop: the tail still runs vfunc +0x90 (physics, integrator 0x02014100) and 0x02014C24.
RG: sub   sp, sp, #4
    mov   r5, r0
    ldr   r12, LTICK
    ldr   r12, [r12]
    cmp   r12, #0
    bxne  lr
    ldr   r12, LSKIP
    bx    r12
LTICK: .word BASE + 0x2FC
LSKIP: .word 0x02014E6D
    .org 0x280
@ MAP: r1 = period. 50000 -> 16667 for every task. The input tasks also run every step now, but RUNG
@ lets them update only on logic ticks (button edges then last exactly one tick, read on that tick).
MAP: ldr   r12, L50000
    cmp   r1, r12
    ldreq r1, L16667
    bx    lr
L50000: .word 50000
L16667: .word 16667
    .org 0x2F0
@ Data: PREV (VBlank counter at the previous step), F (dt * 0x5556), TLAST (last tick = VBlank
@ counter / 3), TICK (1 on logic steps). Not written by the codes.
PREV:  .word 0
F:     .word 0x5556
TLAST: .word 0
TICK:  .word 1
    .org 0x300
@ CT: player controller at 20 Hz. 0x02032498 (player update) calls the controller vfunc +8 of
@ [player+X] every step before the runner, it turns button edges into requests that the states
@ read: off-tick it consumed them. Site 0x020324A0 Thumb "blx", was `ldr r1,[r0]` +
@ `ldr r1,[r1,#8]` (followed by `blx r1`). Off-tick r1 = an empty function.
CT: ldr   r12, LTICK2
    ldr   r12, [r12]
    cmp   r12, #0
    ldrne r1, [r0]
    ldrne r1, [r1, #8]
    adreq r1, CTRET
    bx    lr
CTRET: bx lr
LTICK2: .word BASE + 0x2FC
    .org 0x340
@ CR: player end-of-update 0x02032480 (vfunc +0x90, every step) clears the input requests
@ [player+0x15C] (jump = bit 1 etc.) and [player+0xF6] (u16), then tail-jumps to the physics update
@ 0x020142D4. The states read the requests only on logic ticks, so clear +0x15C only on ticks.
@ The body is CR2 at 0x400.
@ +0xF6 (collision/contact flags set by physics) is cleared every step like the original, so a tick
@ sees the last substep's contacts, not the OR of three (bit 0x20 from a substep broke wall climb).
@ Site 0x02032480 (Thumb, 12 bytes): `bx pc` + nop, ARM `ldr pc,[pc,#-4]`, .word BASE+0x340.
CR: b     CR2
    .org 0x380
@ AB: animation blend. Ratio [[p+0x10]+4] += rate [p+0x1C] until 0 or 0x1000 (cross-fade).
@ Site 0x02071630 (ARM "bl"), was `ldr r2,[r8,#0x1c]`. Returns r2 = rate * dt/3, at least +-1 if nonzero.
AB: ldr   r2, [r8, #0x1c]
    push  {r3}
    ldr   r3, LF3
    ldr   r3, [r3]
    smull r3, r12, r2, r3
    mov   r3, r3, lsr #16
    orr   r12, r3, r12, lsl #16
    cmp   r12, #0
    bne   1f
    cmp   r2, #0
    movgt r12, #1
    movlt r12, #-1
1:  mov   r2, r12
    pop   {r3}
    bx    lr
LF3: .word BASE + 0x2F4
    .org 0x400
@ CR2 (CR body). Clears +0x15C on ticks, +0xF6 every step. Then the movement direction
@ +0x134..+0x13C: the state logic sets it on ticks, but the wall collision callback 0x02035420 (runs
@ in physics every step) overwrites it with the wall normal (y = 0). In the original the logic sets it
@ again before the next step, but at 60 the two off-tick substeps lost the vertical speed (wall grab
@ rose 1/3). So on ticks save it, off ticks restore it before physics. Every playable character (hero
@ and sidekick, vfunc +0x90 thunks to 0x02032480) comes here, so a 4-slot table at TAB:
@ {actor, tick stamp (TLAST), dir x, y, z}, 32 bytes each. Restore only if stamped this tick.
CR2: mov  r2, #0
    ldr   r12, LTICK4
    ldr   r12, [r12]
    cmp   r12, #0
    ldrne r1, L15C
    strne r2, [r0, r1]
    add   r1, r0, #0xf6
    strh  r2, [r1]
    push  {r4-r8}
    ldr   r3, LTAB
    ldr   r8, LTLAST2
    ldr   r8, [r8]
    add   r1, r0, #0x134
    mov   r2, #4
    cmp   r12, #0
    beq   4f
    mov   r7, r3
1:  ldr   r4, [r7]
    cmp   r4, r0
    beq   3f
    add   r7, r7, #32
    subs  r2, r2, #1
    bne   1b
    mov   r7, r3
    mov   r2, #4
2:  ldr   r4, [r7, #4]
    cmp   r4, r8
    bne   3f
    add   r7, r7, #32
    subs  r2, r2, #1
    bne   2b
    b     6f
3:  ldmia r1, {r4-r6}
    str   r0, [r7]
    str   r8, [r7, #4]
    add   r7, r7, #8
    stmia r7, {r4-r6}
    b     6f
4:  ldr   r4, [r3]
    cmp   r4, r0
    bne   5f
    ldr   r4, [r3, #4]
    cmp   r4, r8
    bne   6f
    add   r3, r3, #8
    ldmia r3, {r4-r6}
    stmia r1, {r4-r6}
    b     6f
5:  add   r3, r3, #32
    subs  r2, r2, #1
    bne   4b
6:  pop   {r4-r8}
    ldr   r3, LPHYS
    bx    r3
LTICK4: .word BASE + 0x2FC
LTLAST2: .word BASE + 0x2F8
L15C:   .word 0x15C
LPHYS:  .word 0x020142D5
LTAB:   .word BASE + 0x500
@ TAB at BASE+0x500..0x57F: data, zero at start, never written by the codes.
    .org 0x600
@ TKM: logic tick and dt, computed once per main-loop pass before any task runs. Site 0x02000C70 ARM
@ "bl", was `bl 0x020935A4` (task scheduler). TICK = 1 when VBlank counter / 3 changed since the last
@ tick. In heavy scenes a pass takes 3 VBlanks (CPU bound, ~38 ms per step in the city) and every pass
@ is a tick. Then DTC (dt), then the scheduler.
TKM: push {lr}
    ldr   r1, LVB2
    ldr   r1, [r1]
    ldr   r2, L13t2
    smull r3, r12, r1, r2
    ldr   r2, LTLAST3
    ldr   r3, [r2]
    cmp   r3, r12
    strne r12, [r2]
    movne r3, #1
    moveq r3, #0
    str   r3, [r2, #4]
    bl    DTC
    pop   {lr}
    ldr   pc, LSCHED
LVB2:   .word 0x0210E1D8
L13t2:  .word 0x55555556
LTLAST3: .word BASE + 0x2F8
LSCHED: .word 0x020935A4
    .org 0x680
@ RUNG: run-task 0x0209354C calls the update vfunc with `blx r1` at 0x02093570 (site, ARM "bl").
@ r0 = task, r1 = update. The input tasks (vtables 0x02109B38, 0x02109668, 0x0210B5A8, 0x02102FA0 =
@ input manager 0x02063F94, pressed mask [mgr+0x8A]) update only on ticks, everything else always.
RUNG: ldr  r2, [r0]
    ldr   r3, LVI1
    cmp   r2, r3
    ldrne r3, LVI2
    cmpne r2, r3
    ldrne r3, LVI3
    cmpne r2, r3
    ldrne r3, LVI4
    cmpne r2, r3
    bxne  r1
    ldr   r3, LTICK5
    ldr   r3, [r3]
    cmp   r3, #0
    bxne  r1
    bx    lr
LVI1: .word 0x02109B38
LVI2: .word 0x02109668
LVI3: .word 0x0210B5A8
LVI4: .word 0x02102FA0
LTICK5: .word BASE + 0x2FC
