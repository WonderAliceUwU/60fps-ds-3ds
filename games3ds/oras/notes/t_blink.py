"""nopbisect test: u16 countdown 0x082997C8 (town.st, 30 Hz orig) goes 0x1d -> 0 by -1 per update
(player eye blink timer?)."""
A = 0x082997C8


def check(emu, frames):
    emu.run(2)
    a = emu.read(A, "u16")
    emu.run(8)
    return emu.read(A, "u16") != a
