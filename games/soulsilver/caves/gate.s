@ Pokemon SoulSilver (US), 60 fps gate: 60 only while the field map (overworld) runs freely.
@ Assemble:  tools/asm.py asm 023DF000 -f games/soulsilver/caves/gate.s
@ Patch site: 0x02000DF4 (Thumb) "blx 0x023DF000" replaces `ldr r0,[r4,#0x30]` + `cmp r0,#0`.
@ The following `bne` (0x02000DF8) skips the extra VBlank wait when Z is clear.
@ Original: skip only if gSystem.frameCounter (r4+0x30) != 0 (the step overran a frame).
@ Patch: also skip if the top application is the field system (template.main 0x0203DEBD),
@ FieldSystem.runningFieldMap (+0x6C) is set (0 in battle and child apps: bag, party, Pokedex...)
@ and no field task (+0x10) runs: scripts, dialogue, cutscenes, warps and the battle transition keep
@ their original 30 Hz timing. Writes the decision to FLAG (1 = this step runs at 60) for the
@ rescale caves. Uses r0-r3 (free here).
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
    ldr   r2, [r1, #0x10]       @ field task (script, event, warp, menu app): stay at 30
    cmp   r2, #0
    ldreq r0, [r1, #0x6C]       @ runningFieldMap
    cmp   r0, #0
    movne r0, #1
1:  b     0x023DF330            @ battle check (caves/battlegate.s), then the CPU load check
                                @ (caves/load.s): may force 30, writes FLAG, then
                                @ overlay 1 patches (caves/overlay.s), returns cmp r0,#0 + bx lr
litApp:  .word 0x02111860
litMain: .word 0x0203DEBD
litFlag: .word 0x023DF0F0
