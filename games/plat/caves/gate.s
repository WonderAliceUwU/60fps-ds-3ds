@ Pokemon Platinum (US), 60 fps gate: 60 only while the field map (overworld) is running.
@ Assemble:  tools/asm.py asm 023DF000 -f games/plat/caves/gate.s
@ Patch site: 0x02000DC4 (Thumb) "blx 0x023DF000" replaces `ldr r0,[r4,#0x30]` + `cmp r0,#0`.
@ The following `bne` (0x02000DC8) skips the extra VBlank wait when Z is clear.
@ Original: skip only if gSystem.frameCounter (r4+0x30) != 0 (the step overran a frame).
@ Patch: also skip if the top application is the field system (template.main 0x0203CCCD) and
@ FieldSystem.runningFieldMap (+0x68) is set (0 in battle and in child apps: bag, party, Pokedex...)
@ and no field task (+0x10) runs: scripts, dialogue, cutscenes, warps and the battle transition keep
@ their original 30 Hz timing (fades, WaitTime, camera) without rescaling.
@ Otherwise caves/battlegate.s decides (battles at 60 when the optional extra is on), then 1: below.
@ Writes the decision to FLAG (1 = this step ran at 60) for the rescale caves. Uses r0-r3 (free here).
gate:
    mov   r0, #0
    ldr   r1, litApp
    ldr   r1, [r1, #0xC]        @ sApplication current ApplicationManager
    cmp   r1, #0
    beq   1f
    ldr   r2, [r1, #4]          @ template.main
    ldr   r3, litMain
    cmp   r2, r3
    bne   1f
    ldr   r1, [r1, #0x1C]       @ FieldSystem
    ldr   r2, [r1, #0x10]       @ task (script, event, warp, encounter transition): stay at 30
    cmp   r2, #0
    ldreq r0, [r1, #0x68]       @ runningFieldMap
    cmp   r0, #0
    movne r0, #1
    beq   0x023DF260            @ not the free overworld: battle check (caves/battlegate.s), back to 1:
1:  ldr   r1, litFlag
    strb  r0, [r1]              @ 1 = overworld at 60 this step
    ldr   r1, [r4, #0x30]       @ gSystem.frameCounter
    orr   r0, r0, r1            @ != 0: skip the extra wait
    b     0x023DF120               @ overlay 5 patches (caves/overlay.s), returns cmp r0,#0 + bx lr
litApp:  .word 0x02101D20
litMain: .word 0x0203CCCD
litFlag: .word 0x023DF0F0
