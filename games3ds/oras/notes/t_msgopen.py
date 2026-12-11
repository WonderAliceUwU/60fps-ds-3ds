"""nopbisect test: print::MsgWin 0x08554730 +0x30 (battle_turn.st, 30 Hz) is the window open anim:
0x16 at the menu, then 4, 8, 0xC, 0x10, 0x14 once per update when the move message opens."""
A = 0x08554760


def check(emu, frames):
    for _ in range(frames):
        emu.step(None)
        if emu.read(A) == 8:
            return True
    return False
