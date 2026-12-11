@ Pokemon SoulSilver (US), 60 fps: more overlay 1 patches for ovpatch (caves/overlay.s links here, same
@ entry format: address, original word, patched word, 1 = only while the gate flag is set).
@ Assemble:  tools/asm.py asm 023DFC80 -f games/soulsilver/caves/fxtable.s
@ Emote field effect ("!", "?" over a character, ov1 update 0x02200614, data r4 = effect + 0x30): a bounce
@ (y +0x1C += velocity +0x28, velocity -= 0x2000 per step, from 0x6000, ends when y is exactly 0: 7
@ steps), then a wait of 30 steps (+4). The field effect task runs every step at 60, so: velocity 0x3400,
@ decrement 0x800 (y is 0 again after 14 steps, same peak), wait 60.
fxtable:
    .word 0x022005C4, 0x200660E0, 0x203460E0, 1   @ movs r0,#6 -> #0x34 (initial velocity)
    .word 0x022005C8, 0x62A00300, 0x62A00200, 1   @ lsls r0,r0,#12 -> #8
    .word 0x02200668, 0x2002D005, 0x2008D005, 1   @ movs r0,#2 -> #8 (velocity decrement)
    .word 0x0220066C, 0x03006AA1, 0x02006AA1, 1   @ lsls r0,r0,#12 -> #8
    .word 0x02200688, 0xDB06281E, 0xDB06283C, 1   @ cmp r0,#30 -> #60 (wait)
    .word 0, 0, 0, 0
