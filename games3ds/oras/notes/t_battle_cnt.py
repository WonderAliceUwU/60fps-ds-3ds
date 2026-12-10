"""nopbisect test: the battle sequence frame (seq instance at 0x08553650 in battle_turn.st: +0x10 alive,
+0x14 frame, +0x18 length 0x3C) advances. If the sequence never started (a NOP broke the flow),
report the effect as present so that chunk is not blamed."""
A = 0x08553664


def check(emu, frames):
    emu.run(185)
    if emu.read(A + 4) != 0x3C or emu.read(A - 4) != 1:
        return True
    a = emu.read(A)
    emu.run(15)
    b = emu.read(A)
    if emu.read(A + 4) != 0x3C:
        return True
    return b > a
