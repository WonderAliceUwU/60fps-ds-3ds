"""nopbisect test: task counter 0x085537B8 (battle_turn.st, 30 Hz) counts 1..15 from VBlank 176."""
A = 0x085537B8


def check(emu, frames):
    emu.run(181)
    a = emu.read(A)
    if not 1 <= a <= 15:
        return True
    emu.run(6)
    return emu.read(A) != a
