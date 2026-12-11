@ Pokemon SoulSilver (US), 60 fps gate: 60 only while the field map (overworld) runs freely.
@ Assemble:  tools/asm.py asm 023DF000 -f games/soulsilver/caves/gate.s
@ Patch site: 0x02000DF4 (Thumb) "blx 0x023DF000" replaces `ldr r0,[r4,#0x30]` + `cmp r0,#0`.
@ The following `bne` (0x02000DF8) skips the extra VBlank wait when Z is clear.
@ Original: skip only if gSystem.frameCounter (r4+0x30) != 0 (the step overran a frame).
@ Patch: also skip if the top application is the field system (template.main 0x0203DEBD),
@ FieldSystem.runningFieldMap (+0x6C) is set (0 in battle and child apps: bag, party, Pokedex...)
@ and no field task (+0x10) runs: scripts, dialogue, cutscenes, warps and the battle transition keep
@ their original 30 Hz timing, unless the optional extra enables them (battlegate.s, r1 = 2 for a field
@ task step on the field map, 3 for a free one). Writes the decision to FLAG (1 = this step runs at 60)
@ for the rescale caves. Uses r0-r3, r12 (free here).
gate:
    mov   r0, #0                @ r0 = 1: free overworld step (60)
    mov   r1, #0                @ r1 = 2: field task step on the field map (event), 3: free (battlegate.s)
    ldr   r2, litApp
    ldr   r2, [r2, #0xC]        @ sApplication current ApplicationManager
    cmp   r2, #0
    beq   1f
    ldr   r3, [r2, #4]          @ template.main
    ldr   r12, litMain
    cmp   r3, r12
    bne   1f
    ldr   r2, [r2, #0x1C]       @ FieldSystem
    ldr   r3, [r2, #0x6C]       @ runningFieldMap
    cmp   r3, #0
    beq   1f
    ldr   r3, [r2, #0x10]       @ field task (script, event, warp, menu app)
    cmp   r3, #0
    moveq r0, #1
    moveq r1, #3
    movne r1, #2
1:  b     0x023DF330            @ battle and event check (caves/battlegate.s), then the CPU load check
                                @ (caves/load.s): may force 30, writes FLAG, then
                                @ overlay 1 patches (caves/overlay.s), returns cmp r0,#0 + bx lr
litApp:  .word 0x02111860
litMain: .word 0x0203DEBD
