"""nopbisect test: counter 0x084725FC (battle_turn.st) counts down 0x1E->5 over VBlanks 2-52 at 30 Hz
(bottom-screen action menu closing after a move is chosen)."""
A = 0x084725FC


def check(emu, frames):
    emu.run(10)
    a = emu.read(A)
    emu.run(10)
    return emu.read(A) != a
