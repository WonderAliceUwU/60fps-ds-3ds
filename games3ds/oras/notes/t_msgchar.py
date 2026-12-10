"""nopbisect test: print::MsgWin (0x08554730 in battle_turn.st) char index, byte +0x29, advances while
"Shroomish used Flash!" prints (VBlank 71-110 at 30 Hz)."""
A = 0x08554759


def check(emu, frames):
    emu.run(80)
    a = emu.read(A, "u8")
    emu.run(10)
    if emu.read(0x08554730) != 0x005DF748:
        return True
    return emu.read(A, "u8") != a
