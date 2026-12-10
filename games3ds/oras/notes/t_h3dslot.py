"""nopbisect test: H3dAnimationSlot frame (+0x28 of slot 0x08574244 in battle_turn.st, step +0x30 = 1.0) advances."""
A = 0x0857426C


def check(emu, frames):
    emu.run(4)
    a = emu.read(A, "f32")
    emu.run(8)
    if emu.read(A + 8, "f32") != 1.0:
        return True
    return emu.read(A, "f32") != a
